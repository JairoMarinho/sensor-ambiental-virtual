from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import re
import select
import struct
import termios
from threading import Event, Thread
import tty

from src.integracao.leituras import RepositorioLeituras
from src.sensor_virtual.storage import salvar_registro


LEITURA_DHT = re.compile(rb"Temperatura: (-?\d+(?:\.\d+)?) C, Umidade: (\d+(?:\.\d+)?) % UR")


class ConsumidorSerial:
    """Lê medições do termômetro pela USB CDC, sem usar a rede Wi-Fi."""

    def __init__(
        self,
        porta: str | None,
        repositorio: RepositorioLeituras,
        arquivo: Path,
        dispositivo: str,
    ) -> None:
        if not porta:
            raise ValueError("Informe a porta serial do ESP32-C6")
        self._porta = porta
        self._repositorio = repositorio
        self._arquivo = arquivo
        self._dispositivo = dispositivo
        self._parar = Event()
        self._thread = Thread(target=self._executar, daemon=True)

    def iniciar(self) -> None:
        self._thread.start()

    def encerrar(self) -> None:
        self._parar.set()
        if self._thread.is_alive():
            self._thread.join()

    def _executar(self) -> None:
        while not self._parar.is_set():
            try:
                self._ler_porta()
            except OSError as erro:
                if not self._parar.is_set():
                    print(f"Serial indisponível em {self._porta}: {erro}")
            self._parar.wait(2)

    def _ler_porta(self) -> None:
        porta = os.open(self._porta, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            tty.setraw(porta)
            modo = termios.tcgetattr(porta)
            modo[2] |= termios.CLOCAL | termios.CREAD
            modo[4] = modo[5] = termios.B115200
            termios.tcsetattr(porta, termios.TCSANOW, modo)
            fcntl.ioctl(porta, termios.TIOCMBIS, struct.pack("i", termios.TIOCM_DTR))
            pendente = b""
            while not self._parar.is_set():
                if not select.select([porta], [], [], 0.5)[0]:
                    continue
                bloco = os.read(porta, 4096)
                if not bloco:
                    return
                *linhas, pendente = (pendente + bloco).split(b"\n")
                for linha in linhas:
                    self._registrar(linha)
                if len(pendente) > 1024:
                    pendente = b""
        finally:
            os.close(porta)

    def _registrar(self, linha: bytes) -> None:
        leitura = LEITURA_DHT.fullmatch(linha.strip())
        if leitura is None:
            return
        temperatura, umidade = map(float, leitura.groups())
        try:
            registro = self._repositorio.atualizar({
                "identificador": self._dispositivo,
                "local": "Sala de Aula",
                "data_hora": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "temperatura_c": temperatura,
                "umidade_percentual": umidade,
            })
        except ValueError as erro:
            print(f"Leitura serial inválida: {erro}")
            return
        salvar_registro(self._arquivo, registro)
