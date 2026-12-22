import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "empacotar"))
import montar


def _zip(pasta, versao, extra):
    z = pasta / f"{versao}.zip"
    with zipfile.ZipFile(z, "w") as f:
        for nome in ("Arqueia.exe", "LICENÇA.txt", f"_internal/{extra}"):
            f.writestr(f"Arqueia/{nome}", versao)
    return z


def test_portatil_aberto_troca_o_programa_e_mantem_os_projetos(tmp_path):
    app = tmp_path / "dist/Arqueia"
    assert montar.aberta(_zip(tmp_path, "1", "velho.dll"), tmp_path / "dist")
    (app / "dados").mkdir()
    (app / "dados/projeto.json").write_text("meu")
    assert montar.aberta(_zip(tmp_path, "2", "novo.dll"), tmp_path / "dist")
    assert (app / "Arqueia.exe").read_text() == "2"
    assert [p.name for p in (app / "_internal").iterdir()] == ["novo.dll"]
    assert (app / "dados/projeto.json").read_text() == "meu"


def test_programa_em_uso_nao_e_tocado(tmp_path, monkeypatch):
    app = tmp_path / "dist/Arqueia"
    montar.aberta(_zip(tmp_path, "1", "velho.dll"), tmp_path / "dist")

    def em_uso(*_a, **_k):
        raise PermissionError

    with monkeypatch.context() as m:
        m.setattr(Path, "open", em_uso)
        assert not montar.aberta(tmp_path / "2.zip", tmp_path / "dist")
    assert (app / "Arqueia.exe").read_text() == "1"
    assert (app / "_internal/velho.dll").exists()
