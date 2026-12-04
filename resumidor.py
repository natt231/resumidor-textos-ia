import sys
from pathlib import Path

from google import genai
from pypdf import PdfReader

client = genai.Client()  # lê a chave da variável GEMINI_API_KEY


def ler_arquivo(caminho):
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".pdf":
        leitor = PdfReader(caminho)
        return "\n".join(pagina.extract_text() or "" for pagina in leitor.pages)
    return caminho.read_text(encoding="utf-8")


def resumir(texto):
    resposta = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=f"Resuma o texto abaixo em português, em até 5 tópicos curtos:\n\n{texto}",
    )
    return resposta.text


def main():
    if len(sys.argv) < 2:
        print("Uso: python resumidor.py arquivo.pdf (ou arquivo.txt)")
        return
    texto = ler_arquivo(sys.argv[1])
    print(resumir(texto))


if __name__ == "__main__":
    main()
