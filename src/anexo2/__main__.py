"""Arranque local: python -m anexo2"""
from .web import crear_app

if __name__ == "__main__":
    crear_app().run(host="127.0.0.1", port=5000)
