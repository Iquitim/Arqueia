"""O que os dois escritores de ONNX dividem: juntar operações, constantes e a assinatura do arquivo."""

from __future__ import annotations

from typing import Any

import numpy as np
import onnx
from onnx import TensorProto as T
from onnx import helper as h
from onnx import numpy_helper as nh

OPSET, OPSET_ML, IR = 21, 5, 10


class Conta:
    """Um grafo ONNX em construção. Cada método devolve o nome do valor que criou."""

    def __init__(self) -> None:
        self.nos: list[Any] = []
        self.constantes: list[Any] = []
        self._n = 0

    def _nome(self, letra: str) -> str:
        self._n += 1
        return f"arqueia.{letra}{self._n}"  # o ponto evita bater com o nome de uma coluna

    def c(self, v: Any, tipo: Any = np.float64) -> str:
        k = self._nome("c")
        self.constantes.append(nh.from_array(np.asarray(v, tipo), k))
        return k

    def i(self, *v: int) -> str:
        return self.c(list(v), np.int64)

    def um(self, v: int) -> str:
        """Um inteiro sozinho, sem lista em volta: é o que o Gather pede para tirar uma dimensão."""
        return self.c(v, np.int64)

    def textos(self, nome: str, v: list[str]) -> str:
        self.constantes.append(h.make_tensor(f"arqueia.{nome}", T.STRING, [len(v)], [q.encode() for q in v]))
        return f"arqueia.{nome}"

    def op(self, tipo: str, *de: str, dom: str = "", saida: str | None = None, **a: Any) -> str:
        k = saida or self._nome("v")
        self.nos.append(h.make_node(tipo, list(de), [k], domain=dom, **a))
        return k

    def ops(self, tipo: str, *de: str, saidas: int, **a: Any) -> list[str]:
        ks = [self._nome("v") for _ in range(saidas)]
        self.nos.append(h.make_node(tipo, list(de), ks, **a))
        return ks

    def fechar(self, nome: str, entradas: list[Any], saidas: list[Any], notas: dict[str, str]) -> bytes:
        g = h.make_graph(self.nos, nome, entradas, saidas, self.constantes)
        m = h.make_model(g, opset_imports=[h.make_opsetid("", OPSET), h.make_opsetid("ai.onnx.ml", OPSET_ML)], producer_name="Arqueia", ir_version=IR)
        h.set_model_props(m, notas)
        onnx.checker.check_model(m)
        return m.SerializeToString()


def entrada(nome: str, tipo: int, forma: list[Any]) -> Any:
    return h.make_tensor_value_info(nome, tipo, forma)
