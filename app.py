import streamlit as st


st.set_page_config(page_title="Exercicios de Contabilidade", layout="wide")


def brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def init_state():
    if "balanco" not in st.session_state:
        st.session_state.balanco = {
            "ativo": [
                {"nome": "Caixa e Equivalentes", "valor": 0.0},
                {"nome": "Contas a Receber", "valor": 0.0},
                {"nome": "Estoques", "valor": 0.0},
                {"nome": "Imobilizado", "valor": 0.0},
            ],
            "passivo": [
                {"nome": "Fornecedores", "valor": 0.0},
                {"nome": "Emprestimos Curto Prazo", "valor": 0.0},
                {"nome": "Emprestimos Longo Prazo", "valor": 0.0},
            ],
            "pl": [
                {"nome": "Capital Social", "valor": 0.0},
                {"nome": "Reservas de Lucro", "valor": 0.0},
            ],
        }
    if "peps_lotes" not in st.session_state:
        st.session_state.peps_lotes = []
    if "peps_hist" not in st.session_state:
        st.session_state.peps_hist = []
    if "ueps_lotes" not in st.session_state:
        st.session_state.ueps_lotes = []
    if "ueps_hist" not in st.session_state:
        st.session_state.ueps_hist = []


def render_grupo_contas(grupo_key: str, titulo: str, key_prefix: str):
    st.markdown(f"**{titulo}**")
    contas = st.session_state.balanco[grupo_key]
    remover_idx = None

    for i, conta in enumerate(contas):
        c_nome, c_valor, c_del = st.columns([2.4, 1.3, 0.5])
        conta["nome"] = c_nome.text_input(
            "Nome da conta",
            value=conta["nome"],
            key=f"{key_prefix}_nome_{i}",
            label_visibility="collapsed",
            placeholder="Ex: Clientes, ICMS a Recuperar...",
        ).strip() or f"Conta {i + 1}"
        conta["valor"] = c_valor.number_input(
            "Valor",
            min_value=0.0,
            value=float(conta["valor"]),
            step=100.0,
            key=f"{key_prefix}_valor_{i}",
            label_visibility="collapsed",
        )
        if c_del.button("Remover", key=f"{key_prefix}_del_{i}"):
            remover_idx = i

    if remover_idx is not None:
        contas.pop(remover_idx)
        st.rerun()

    if st.button(f"+ Adicionar conta em {titulo}", key=f"{key_prefix}_add"):
        contas.append({"nome": "Nova conta", "valor": 0.0})
        st.rerun()


def modulo_balanco():
    st.subheader("Balanco Patrimonial")
    st.caption("Edite nome e valor de cada conta conforme o exercicio.")

    col1, col2, col3 = st.columns(3)
    with col1:
        render_grupo_contas("ativo", "Ativo", "at")
    with col2:
        render_grupo_contas("passivo", "Passivo", "pa")
    with col3:
        render_grupo_contas("pl", "Patrimonio Liquido", "pl")

    total_ativo = sum(x["valor"] for x in st.session_state.balanco["ativo"])
    total_passivo = sum(x["valor"] for x in st.session_state.balanco["passivo"])
    total_pl = sum(x["valor"] for x in st.session_state.balanco["pl"])
    total_pp = total_passivo + total_pl

    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Ativo", brl(total_ativo))
    c2.metric("Total Passivo + PL", brl(total_pp))
    c3.metric("Diferenca", brl(abs(total_ativo - total_pp)))

    if abs(total_ativo - total_pp) < 0.01:
        st.success("Balanco equilibrado: Ativo = Passivo + PL")
    else:
        st.error("Balanco desequilibrado: ajuste os lancamentos.")

    if st.button("Zerar balanco"):
        for conta in st.session_state.balanco["ativo"]:
            conta["valor"] = 0.0
        for conta in st.session_state.balanco["passivo"]:
            conta["valor"] = 0.0
        for conta in st.session_state.balanco["pl"]:
            conta["valor"] = 0.0
        st.rerun()


def registrar_entrada(prefixo: str, lotes_key: str, hist_key: str):
    with st.form(f"{prefixo}_entrada"):
        data = st.text_input("Data", placeholder="dd/mm/aaaa")
        item = st.text_input("Item/Conta", placeholder="Ex: Produto A, Mercadoria XPTO")
        qtd = st.number_input("Quantidade", min_value=1, step=1)
        custo = st.number_input("Custo unitario (R$)", min_value=0.01, step=0.01)
        enviar = st.form_submit_button("Registrar entrada")
    if enviar:
        nome_item = item.strip() or "Item sem nome"
        st.session_state[lotes_key].append([nome_item, int(qtd), float(custo)])
        st.session_state[hist_key].append(
            {
                "tipo": "E",
                "data": data,
                "item": nome_item,
                "qtd": int(qtd),
                "custo": float(custo),
                "total": float(qtd) * float(custo),
            }
        )
        st.success("Entrada registrada.")


def registrar_saida_peps():
    estoque = sum(l[1] for l in st.session_state.peps_lotes)
    if estoque <= 0:
        st.warning("Sem estoque no PEPS.")
        return
    itens_disponiveis = sorted({l[0] for l in st.session_state.peps_lotes})
    with st.form("peps_saida"):
        data = st.text_input("Data da saida", placeholder="dd/mm/aaaa")
        item = st.selectbox("Item/Conta", itens_disponiveis)
        qtd = st.number_input("Quantidade a retirar", min_value=1, step=1)
        enviar = st.form_submit_button("Registrar saida")
    if enviar:
        qtd = int(qtd)
        estoque_item = sum(l[1] for l in st.session_state.peps_lotes if l[0] == item)
        if qtd > estoque_item:
            st.error(f"Quantidade insuficiente para {item}. Estoque: {estoque_item}")
            return
        cmv = 0.0
        restante = qtd
        for lote in st.session_state.peps_lotes:
            if restante == 0:
                break
            if lote[0] != item:
                continue
            usar = min(lote[1], restante)
            cmv += usar * lote[2]
            lote[1] -= usar
            restante -= usar
        st.session_state.peps_lotes = [l for l in st.session_state.peps_lotes if l[1] > 0]
        st.session_state.peps_hist.append(
            {"tipo": "S", "data": data, "item": item, "qtd": qtd, "custo": cmv / qtd, "total": cmv}
        )
        st.success(f"Saida registrada para {item}. CMV: {brl(cmv)}")


def registrar_saida_ueps():
    estoque = sum(l[1] for l in st.session_state.ueps_lotes)
    if estoque <= 0:
        st.warning("Sem estoque no UEPS.")
        return
    itens_disponiveis = sorted({l[0] for l in st.session_state.ueps_lotes})
    with st.form("ueps_saida"):
        data = st.text_input("Data da saida", placeholder="dd/mm/aaaa")
        item = st.selectbox("Item/Conta", itens_disponiveis)
        qtd = st.number_input("Quantidade a retirar", min_value=1, step=1)
        enviar = st.form_submit_button("Registrar saida")
    if enviar:
        qtd = int(qtd)
        estoque_item = sum(l[1] for l in st.session_state.ueps_lotes if l[0] == item)
        if qtd > estoque_item:
            st.error(f"Quantidade insuficiente para {item}. Estoque: {estoque_item}")
            return
        cmv = 0.0
        restante = qtd
        for lote in reversed(st.session_state.ueps_lotes):
            if restante == 0:
                break
            if lote[0] != item:
                continue
            usar = min(lote[1], restante)
            cmv += usar * lote[2]
            lote[1] -= usar
            restante -= usar
        st.session_state.ueps_lotes = [l for l in st.session_state.ueps_lotes if l[1] > 0]
        st.session_state.ueps_hist.append(
            {"tipo": "S", "data": data, "item": item, "qtd": qtd, "custo": cmv / qtd, "total": cmv}
        )
        st.success(f"Saida registrada para {item}. CMV: {brl(cmv)}")


def tabela_historico(hist):
    if not hist:
        st.info("Nenhum movimento ainda.")
        return
    st.dataframe(hist, use_container_width=True)
    total_compras = sum(x["total"] for x in hist if x["tipo"] == "E")
    total_cmv = sum(x["total"] for x in hist if x["tipo"] == "S")
    c1, c2 = st.columns(2)
    c1.metric("Total Compras", brl(total_compras))
    c2.metric("CMV Total", brl(total_cmv))


def modulo_peps():
    st.subheader("Metodo PEPS (FIFO)")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Entrada**")
        registrar_entrada("peps", "peps_lotes", "peps_hist")
    with c2:
        st.markdown("**Saida**")
        registrar_saida_peps()
    st.markdown("**Historico PEPS**")
    tabela_historico(st.session_state.peps_hist)
    if st.button("Zerar PEPS"):
        st.session_state.peps_lotes = []
        st.session_state.peps_hist = []
        st.rerun()


def modulo_ueps():
    st.subheader("Metodo UEPS (LIFO)")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Entrada**")
        registrar_entrada("ueps", "ueps_lotes", "ueps_hist")
    with c2:
        st.markdown("**Saida**")
        registrar_saida_ueps()
    st.markdown("**Historico UEPS**")
    tabela_historico(st.session_state.ueps_hist)
    if st.button("Zerar UEPS"):
        st.session_state.ueps_lotes = []
        st.session_state.ueps_hist = []
        st.rerun()


def deprec_linear(valor, vr, vida):
    base = valor - vr
    anual = base / vida
    acumulada = 0.0
    out = []
    for ano in range(1, vida + 1):
        acumulada += anual
        out.append((ano, anual, acumulada, valor - acumulada))
    return out


def deprec_sda(valor, vr, vida):
    soma = vida * (vida + 1) / 2
    base = valor - vr
    acumulada = 0.0
    out = []
    for ano in range(1, vida + 1):
        fator = (vida - ano + 1) / soma
        dep = base * fator
        acumulada += dep
        out.append((ano, dep, acumulada, valor - acumulada))
    return out


def deprec_ddb(valor, vr, vida):
    taxa = 2 / vida
    atual = valor
    acumulada = 0.0
    out = []
    for ano in range(1, vida + 1):
        dep = atual * taxa
        if ano == vida or (atual - dep) < vr:
            dep = max(atual - vr, 0)
        acumulada += dep
        atual -= dep
        out.append((ano, dep, acumulada, atual))
        if atual <= vr:
            break
    return out


def mostrar_tabela_dep(nome, dados):
    st.markdown(f"**{nome}**")
    st.dataframe(
        [
            {
                "Ano": x[0],
                "Depreciacao": brl(x[1]),
                "Acumulada": brl(x[2]),
                "Valor Liquido": brl(x[3]),
            }
            for x in dados
        ],
        use_container_width=True,
    )


def modulo_depreciacao():
    st.subheader("Depreciacao")
    with st.form("dep_form"):
        nome = st.text_input("Nome do ativo", value="Maquina X")
        valor = st.number_input("Valor de aquisicao (R$)", min_value=0.01, value=10000.0)
        vr = st.number_input("Valor residual (R$)", min_value=0.0, value=1000.0)
        vida = st.number_input("Vida util (anos)", min_value=1, max_value=100, value=10, step=1)
        metodo = st.selectbox(
            "Metodo",
            [
                "Linear",
                "Soma dos Digitos",
                "Saldo Decrescente (Duplo Declinio)",
                "Comparar todos",
            ],
        )
        calcular = st.form_submit_button("Calcular")

    st.caption("Vida util aceita de 1 a 100 anos. Use livremente para exercicios de longo prazo.")

    if calcular:
        st.write(f"Ativo: **{nome}**")
        st.write(f"Base depreciavel: **{brl(valor - vr)}**")
        vida = int(vida)
        if metodo == "Linear":
            mostrar_tabela_dep("Linear", deprec_linear(valor, vr, vida))
        elif metodo == "Soma dos Digitos":
            mostrar_tabela_dep("Soma dos Digitos", deprec_sda(valor, vr, vida))
        elif metodo == "Saldo Decrescente (Duplo Declinio)":
            mostrar_tabela_dep("Saldo Decrescente", deprec_ddb(valor, vr, vida))
        else:
            c1, c2, c3 = st.columns(3)
            with c1:
                mostrar_tabela_dep("Linear", deprec_linear(valor, vr, vida))
            with c2:
                mostrar_tabela_dep("Soma dos Digitos", deprec_sda(valor, vr, vida))
            with c3:
                mostrar_tabela_dep("Saldo Decrescente", deprec_ddb(valor, vr, vida))


def main():
    init_state()
    st.title("Plataforma de Exercicios Contabeis (Online)")
    st.caption("Pratique balanco, estoque (PEPS/UEPS) e depreciacao direto no navegador.")

    abas = st.tabs(["Balanco", "PEPS", "UEPS", "Depreciacao"])
    with abas[0]:
        modulo_balanco()
    with abas[1]:
        modulo_peps()
    with abas[2]:
        modulo_ueps()
    with abas[3]:
        modulo_depreciacao()


if __name__ == "__main__":
    main()
