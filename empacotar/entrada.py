"""Ponto de partida do executável. O freeze_support vem antes de tudo: os treinos rodam em cópias deste programa."""

import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from arqueia.janela import main

    main()
