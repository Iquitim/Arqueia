from pathlib import Path

import pytest

from arqueia.config import Pastas
from arqueia.servico.laboratorio import Laboratorio


def pytest_configure():
    """O que é gerado mora em build/, que pode não existir em uma pasta recém-limpa."""
    (Path(__file__).parents[1] / "build").mkdir(exist_ok=True)


@pytest.fixture(autouse=True)
def data_fixa(monkeypatch):
    """As datas dos exemplos partem de hoje. Nos testes, hoje é sempre o mesmo dia (RF-833)."""
    monkeypatch.setenv("ARQUEIA_HOJE", "2026-12-22")


@pytest.fixture
def lab(tmp_path):
    l = Laboratorio(Pastas(tmp_path))
    yield l
    l.fechar()
