from pathlib import Path

import pytest

from arqueia.config import Pastas
from arqueia.servico.laboratorio import Laboratorio


def pytest_configure():
    """O que é gerado mora em build/, que pode não existir em uma pasta recém-limpa."""
    (Path(__file__).parents[1] / "build").mkdir(exist_ok=True)


@pytest.fixture
def lab(tmp_path):
    l = Laboratorio(Pastas(tmp_path))
    yield l
    l.fechar()
