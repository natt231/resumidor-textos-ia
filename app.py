import json
from datetime import datetime
from pathlib import Path

import streamlit as st
from pypdf import PdfReader

from resumidor import client

MODELO = "gemini-3.1-flash-lite"
ARQUIVO_HISTORICO = Path("historico.json")

TAMANHOS = {
    "Curto": "de forma bem curta (até 3 itens ou 3 frases)",
    "Médio": "de forma equilibrada (até 5 itens ou um parágrafo médio)",
    "Detalhado": "de forma detalhada (até 10 itens ou vários parágrafos)",
}

st.set_page_config(page_title="Resumidor de Textos", page_icon="📄", layout="wide")


def carregar_historico():
    if ARQUIVO_HISTORICO.exists():
        return json.loads(ARQUIVO_HISTORICO.read_text(encoding="utf-8"))
    return []


def salvar_historico(historico):
    ARQUIVO_HISTORICO.write_text(
        json.dumps(historico, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def ler_upload(arquivo):
    if arquivo.name.lower().endswith(".pdf"):
        leitor = PdfReader(arquivo)
        return "\n".join(pagina.extract_text() or "" for pagina in leitor.pages)
    return arquivo.read().decode("utf-8")


def gerar_resumo(texto, tamanho, formato):
    estilo = "em tópicos (lista com marcadores)" if formato == "Tópicos" else "em texto corrido"
    pedido = f"Resuma o texto abaixo em português, {estilo}, {TAMANHOS[tamanho]}:\n\n{texto}"
    resposta = client.models.generate_content(model=MODELO, contents=pedido)
    return resposta.text


historico = carregar_historico()

with st.sidebar:
    st.header("⚙️ Opções do resumo")
    tamanho = st.radio("Tamanho", list(TAMANHOS.keys()), index=1)
    formato = st.radio("Formato", ["Tópicos", "Parágrafo"])

    st.divider()
    st.header("🕘 Histórico")
    busca = st.text_input("🔍 Buscar", placeholder="Nome do arquivo ou uma palavra")
    encontrados = [
        item
        for item in reversed(historico)
        if busca.lower() in (item["nome"] + " " + item["resumo"]).lower()
    ]
    if not historico:
        st.caption("Nenhum resumo salvo ainda.")
    elif not encontrados:
        st.caption("Nada encontrado.")
    for item in encontrados:
        if st.button(f"📄 {item['nome']} · {item['data']}", key=f"h{item['id']}"):
            st.session_state["aberto"] = item["id"]

st.title("📄 Resumidor de Textos com IA")
st.caption("Envie um PDF ou texto e receba um resumo em segundos")

aberto = st.session_state.get("aberto")
item_aberto = next((i for i in historico if i["id"] == aberto), None)

if item_aberto:
    if st.button("➕ Novo resumo"):
        st.session_state["aberto"] = None
        st.rerun()

    st.subheader(f"📚 {item_aberto['nome']} ({item_aberto['data']})")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📑 Arquivo")
        st.text_area("Conteúdo", item_aberto["texto"], height=500, disabled=True)
    with col2:
        st.subheader("🤖 Resumo da IA")
        st.markdown(item_aberto["resumo"])
        st.download_button("⬇️ Baixar resumo", item_aberto["resumo"], file_name="resumo.txt")
else:
    arquivo = st.file_uploader("Envie seu arquivo", type=["pdf", "txt"])

    if arquivo:
        texto = ler_upload(arquivo)
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📑 Arquivo")
            st.text_area("Conteúdo", texto, height=500, disabled=True)

        with col2:
            st.subheader("🤖 Resumo da IA")
            if st.button("Resumir", type="primary"):
                resumo = None
                with st.spinner("Resumindo..."):
                    try:
                        resumo = gerar_resumo(texto, tamanho, formato)
                    except Exception:
                        st.error("O Gemini está ocupado agora 😅 Espere um pouquinho e tente de novo.")
                if resumo:
                                        agora = datetime.now()
                    novo = {
                        "id": agora.strftime("%Y%m%d%H%M%S%f"),
                        "nome": arquivo.name,
                        "data": agora.strftime("%d/%m/%Y %H:%M"),
                        "texto": texto,
                        "resumo": resumo,
                    }
                    historico.append(novo)
                    salvar_historico(historico)
                    st.session_state["aberto"] = novo["id"]
                    st.rerun()
    else:
        st.info("Envie um arquivo para começar")
        