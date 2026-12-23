#pragma once

constexpr float LIMITE_FRIO = 18.0f;
constexpr float LIMITE_CALOR = 30.0f;
enum class Condicao { Frio, Confortavel, Calor, UmidadeAlta, UmidadeBaixa };

// Mesma prioridade da API. Os limites são regras do projeto.
inline Condicao classificar(float t, float ur) {
  if (t >= LIMITE_CALOR) return Condicao::Calor;
  if (t <= LIMITE_FRIO) return Condicao::Frio;
  if (ur >= 80.0f) return Condicao::UmidadeAlta;
  if (ur <= 30.0f) return Condicao::UmidadeBaixa;
  return Condicao::Confortavel;
}
