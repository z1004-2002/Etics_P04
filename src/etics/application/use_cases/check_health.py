"""État de l'API : base de données et limites LLM configurées."""

from etics.application.ports.api_queries import HealthProbe
from etics.application.read_models import HealthReport


class CheckHealth:
    """Le quota LLM restant n'est pas connu hors d'un run : on expose les plafonds configurés."""

    def __init__(
        self,
        *,
        probe: HealthProbe,
        llm_backend: str,
        llm_model: str,
        llm_max_calls_per_run: int,
        llm_token_budget: int,
    ) -> None:
        self._probe = probe
        self._llm = (llm_backend, llm_model, llm_max_calls_per_run, llm_token_budget)

    def execute(self) -> HealthReport:
        database = self._probe.database_status()
        backend, model, max_calls, budget = self._llm
        return HealthReport(
            status="ok" if database == "ok" else "degrade",
            database=database,
            llm_backend=backend,
            llm_model=model,
            llm_max_calls_per_run=max_calls,
            llm_token_budget=budget,
        )
