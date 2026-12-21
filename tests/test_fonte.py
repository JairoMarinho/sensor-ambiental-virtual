import json
from pathlib import Path
import unittest
from unittest.mock import Mock

from src.mqtt.fonte import publicar, serie
from src.integracao.serial import interpretar
from src.sensor_virtual.storage import carregar_leituras


class TesteFonteReal(unittest.TestCase):
    def test_par_temperatura_umidade(self):
        dado = interpretar(b"Temperatura: 31.3 C, Umidade: 65.0 % UR\r", "esp")
        self.assertEqual(dado["temperatura_c"], 31.3)
        self.assertEqual(dado["umidade_percentual"], 65)
        self.assertEqual(dado["identificador"], "esp")
        self.assertTrue(dado["data_hora"].endswith("+00:00"))

    def test_ignora_diagnostico_serial(self):
        self.assertIsNone(interpretar(b"Falha ao ler DHT11 no GPIO0", "esp"))
        with self.assertRaises(ValueError):
            interpretar(b"Temperatura: 31.3 C, Umidade: 101.0 % UR", "esp")

    def test_reproducao_preserva_base(self):
        arquivo = Path("exemplos/sala-2026-12-10.jsonl")
        base = carregar_leituras(arquivo)
        self.assertEqual(len(base), 3747)
        self.assertEqual(list(serie(arquivo, 0)), base)

    def test_exige_confirmacao_qos_1(self):
        cliente = Mock()
        envio = cliente.publish.return_value
        envio.rc = 0
        envio.is_published.return_value = False
        with self.assertRaises(TimeoutError):
            publicar(cliente, "teste", {"id": 1})
        cliente.publish.assert_called_once_with("teste", json.dumps({"id": 1}), qos=1)
        envio.wait_for_publish.assert_called_once_with(timeout=5)
