from pathlib import Path

from agente.analise import Analise, Requisito
from agente.config import carregar_regras
from agente.nota import Resultado, pontuar
from agente.vaga import Vaga

REGRAS = carregar_regras(Path(__file__).parent / "fixtures" / "regras.yaml")


def vaga(**kw) -> Vaga:
    base = dict(
        fonte="gupy", id_fonte="12903326", titulo="Analista de Dados Jr", empresa="Finx",
        cidade=None, modalidade=None, url="https://finx.gupy.io/job/x", url_candidatura=None,
        destino="gupy", descricao="", publicada_em="2026-11-17", salario_min=None, salario_max=None,
    )
    base.update(kw)
    return Vaga(**base)


def req(obrig: bool, cob: str, hid: str | None = None) -> Requisito:
    return Requisito(texto="r", obrigatorio=obrig, cobertura=cob, habilidade_id=hid)


def analise(obr=(), des=(), nivel="junior", frente="dados", sinais=(),
            modalidade="remote", cidade=None, smin=None, smax=None) -> Analise:
    return Analise(frente, nivel, list(obr) + list(des), list(sinais), modalidade, cidade, smin, smax)


def completo(**kw) -> Analise:
    obr = [req(True, "sim", "sql")] * 4 + [req(True, "nao")]
    des = [req(False, "sim", "python"), req(False, "nao"), req(False, "nao")]
    return analise(obr=obr, des=des, sinais=["Auxílio Educação"], **kw)


def test_exemplo_completo():
    r = pontuar(vaga(), completo(), REGRAS)
    assert r == Resultado(84, "fila_automatica", "4/5 obrigatórios, 1/3 desejáveis, júnior, dados, +carreira")


def test_parcial_vale_meio():
    a = analise(obr=[req(True, "sim", "sql"), req(True, "parcial", "python")], nivel="pleno", frente="dev")
    r = pontuar(vaga(destino="linkedin_simplificada", fonte="linkedin"), a, REGRAS)
    assert r == Resultado(79, "envie_voce", "1/2 obrigatórios (+1 parcial), sem desejáveis, pleno, dev")


def test_vaga_sem_requisitos():
    r = pontuar(vaga(), analise(nivel="nao_informado", frente="dados"), REGRAS)
    assert (r.nota, r.decisao) == (61, "descartar")
    assert r.motivo == "sem requisitos claros, sem desejáveis, nível não informado, dados"


def test_senior_descarta():
    assert pontuar(vaga(), completo(), REGRAS) and pontuar(vaga(), analise(nivel="senior"), REGRAS) == \
        Resultado(0, "descartar", "nível senior rejeitado")


def test_fora_das_frentes():
    assert pontuar(vaga(), analise(frente="fora"), REGRAS) == Resultado(0, "descartar", "fora das frentes")


def test_salario_abaixo():
    r = pontuar(vaga(salario_max=2500), completo(), REGRAS)
    assert r == Resultado(0, "descartar", "salário até R$ 2500 < mínimo R$ 3000")


def test_salario_nao_informado_nao_descarta():
    r = pontuar(vaga(salario_min=None, salario_max=None), completo(smin=None, smax=None), REGRAS)
    assert r.decisao != "descartar"


def test_presencial_outra_cidade():
    r = pontuar(vaga(), analise(modalidade="on-site", cidade="Ribeirão Preto"), REGRAS)
    assert r == Resultado(0, "descartar", "presencial/híbrido fora das cidades aceitas")


def test_remoto_qualquer_cidade():
    r = pontuar(vaga(), completo(modalidade="remote", cidade="Ribeirão Preto"), REGRAS)
    assert r.decisao != "descartar"


def test_cidade_com_acento_casa():
    r = pontuar(vaga(cidade="SAO PAULO"), completo(modalidade="on-site"), REGRAS)
    assert r.decisao != "descartar"


def test_bonus_carreira_limitado():
    obr = [req(True, "sim", "sql")] * 4 + [req(True, "nao")]
    des = [req(False, "sim", "python"), req(False, "nao"), req(False, "nao")]
    a = analise(obr=obr, des=des, sinais=["a", "b", "c"])
    assert pontuar(vaga(), a, REGRAS).nota == 89


def test_outra_tech_e_trainee():
    a = analise(obr=[req(True, "sim", "sql")], nivel="trainee", frente="outra_tech")
    assert pontuar(vaga(), a, REGRAS).nota == 79


def test_destino_desconhecido_vai_para_voce():
    r = pontuar(vaga(destino="desconhecido"), completo(), REGRAS)
    assert r.decisao == "envie_voce"


from dataclasses import replace  # noqa: E402

REGRAS_EXC = replace(REGRAS, salario_minimo=4500, salario_minimo_excecao=3000, nota_minima_excecao_salario=80)


def test_salario_na_faixa_de_excecao_com_nota_alta_passa():
    r = pontuar(vaga(salario_max=3500), completo(), REGRAS_EXC)
    assert (r.nota, r.decisao) == (84, "fila_automatica")
    assert r.motivo.endswith(", salário até R$ 3500 aceito pela nota")


def test_salario_na_faixa_de_excecao_com_nota_baixa_descarta():
    a = analise(obr=[req(True, "sim", "sql"), req(True, "parcial", "python")], nivel="pleno", frente="dev")
    r = pontuar(vaga(salario_max=3500), a, REGRAS_EXC)
    assert r == Resultado(79, "descartar", "salário até R$ 3500 < mínimo R$ 4500 (nota 79 < 80 para exceção)")


def test_salario_abaixo_do_piso_de_excecao_descarta_sempre():
    r = pontuar(vaga(salario_max=2500), completo(), REGRAS_EXC)
    assert r == Resultado(0, "descartar", "salário até R$ 2500 < mínimo R$ 3000")


def test_salario_acima_do_minimo_sem_observacao():
    r = pontuar(vaga(salario_max=5000), completo(), REGRAS_EXC)
    assert r.decisao == "fila_automatica" and "aceito pela nota" not in r.motivo


def test_empresa_nao_identificada_descarta():
    for nome in ["", "Empresa Confidencial", "Confidential"]:
        assert pontuar(vaga(empresa=nome), completo(), REGRAS) == Resultado(0, "descartar", "empresa não identificada")


from agente.nota import filtro_previo  # noqa: E402


def test_filtro_previo_aprova_vaga_ok():
    assert filtro_previo(vaga(titulo="Analista de Dados Pleno", modalidade="remote"), REGRAS) is None


def test_filtro_previo_nivel_no_titulo():
    assert filtro_previo(vaga(titulo="Analista de Dados Sr"), REGRAS) == "nível senior no título"
    assert filtro_previo(vaga(titulo="Coordenador de BI"), REGRAS) == "nível lideranca no título"
    assert filtro_previo(vaga(titulo="Data Strategy Coordinator"), REGRAS) == "nível lideranca no título"
    assert filtro_previo(vaga(titulo="Diretora de Dados"), REGRAS) == "nível lideranca no título"


def test_filtro_previo_dados_da_vaga():
    assert filtro_previo(vaga(empresa="Confidencial"), REGRAS) == "empresa não identificada"
    assert filtro_previo(vaga(salario_max=2500), REGRAS) == "salário até R$ 2500 < mínimo R$ 3000"
    assert filtro_previo(vaga(modalidade="on-site", cidade="Ribeirão Preto"), REGRAS) == \
        "presencial/híbrido fora das cidades aceitas"
    regras = replace(REGRAS, modalidades=["remote"])
    assert filtro_previo(vaga(modalidade="hybrid", cidade="São Paulo"), regras) == "modalidade hybrid não aceita"


def test_filtro_previo_sem_dados_nao_descarta():
    assert filtro_previo(vaga(modalidade=None, cidade=None, salario_max=None), REGRAS) is None


def req_central(cob, hid=None, texto="Java"):
    return Requisito(texto=texto, obrigatorio=True, cobertura=cob, habilidade_id=hid, central=True)


def test_central_sem_cobertura_fica_abaixo_do_corte():
    obr = [req(True, "sim", "sql")] * 4 + [req_central("nao", texto="Java e Spring Boot")]
    r = pontuar(vaga(), analise(obr=obr, sinais=["PDI"]), REGRAS)
    assert (r.nota, r.decisao) == (64, "descartar")
    assert r.motivo.endswith(", sem requisito central: Java e Spring Boot")


def test_central_parcial_limita_a_80():
    obr = [req(True, "sim", "sql")] * 4 + [req_central("parcial", "python", texto="RPA (UiPath)")]
    r = pontuar(vaga(), analise(obr=obr, sinais=["PDI", "mentoria", "trilha"]), REGRAS)
    assert r.nota == 80 and r.decisao == "fila_automatica"
    assert r.motivo.endswith(", requisito central parcial: RPA (UiPath)")


def test_central_coberto_nao_limita():
    obr = [req(True, "sim", "sql")] * 4 + [req_central("sim", "sql", texto="SQL")]
    r = pontuar(vaga(), analise(obr=obr, sinais=["PDI"]), REGRAS)
    assert r.nota > 80 and "central" not in r.motivo


def test_junior_sem_requisitos_nao_entra_na_fila():
    r = pontuar(vaga(), analise(nivel="junior", frente="dados"), REGRAS)
    assert (r.nota, r.decisao) == (64, "descartar")
    assert r.motivo.startswith("sem requisitos claros")


def test_filtro_previo_titulo_com_varios_niveis_deixa_para_a_analise():
    for titulo in ["Desenvolvedor PHP Pleno/Sênior", "Analista de Dados Jr/Pl/Sr", "Lead Generation Analyst Júnior"]:
        assert filtro_previo(vaga(titulo=titulo), REGRAS) is None, titulo
    assert filtro_previo(vaga(titulo="Analista de Dados Sr"), REGRAS) == "nível senior no título"


# Vagas afirmativas: só servem as que incluem pessoas LGBTQIA+.
def test_filtro_previo_afirmativa_para_outro_grupo():
    for titulo in ("Engenheiro (a) de Dados Júnior (Vaga Exclusiva PCD)",
                   "Mulheres em Tech e Dados (Banco de Talentos)",
                   "Analista de Dados - Vaga afirmativa para pessoas negras",
                   "Desenvolvedora Jr | Exclusiva para Pessoas com Deficiência",
                   "Associate Software Engineer, PWD"):
        assert filtro_previo(vaga(titulo=titulo), REGRAS) == "vaga afirmativa para outro grupo", titulo


def test_filtro_previo_afirmativa_que_inclui_lgbtqia_passa():
    for titulo in ("Analista de Dados (Vaga afirmativa para pessoas LGBTQIA+)",
                   "Dev Jr - Mulheres e pessoas LGBTQIAPN+",
                   "Analista de Negócios Pleno"):  # "negocios" não é "negros"
        assert filtro_previo(vaga(titulo=titulo), REGRAS) is None, titulo


def test_pontuar_descarta_afirmativa_de_outro_grupo_vista_na_analise():
    a = completo()
    a.afirmativa = "outro_grupo"
    assert pontuar(vaga(), a, REGRAS) == Resultado(0, "descartar", "vaga afirmativa para outro grupo")
    a.afirmativa = "inclui_perfil"
    assert pontuar(vaga(), a, REGRAS).decisao == "fila_automatica"


def test_filtro_previo_afirmativa_nao_exclusiva_passa():
    titulo = "Analista de Manutenção II (Dados) - Acessível também para pessoas com deficiência) - CMM"
    assert filtro_previo(vaga(titulo=titulo), REGRAS) is None


from agente.nota import cidade_no_titulo  # noqa: E402


def test_cidade_no_titulo():
    assert cidade_no_titulo("ANALISTA DE DADOS PL, HÍBRIDA - VALINHOS/SP.") == "VALINHOS"
    assert cidade_no_titulo("Analista - São Paulo - SP") == "São Paulo"
    assert cidade_no_titulo("Dev Jr - São José dos Campos/SP") == "São José dos Campos"
    for titulo in ("Analista de Dados Pleno", "Analista de BI - SP", "Analista BI/BA", "Analista de Sistemas/TI"):
        assert cidade_no_titulo(titulo) is None, titulo


def test_cidade_do_titulo_vence_a_informada():
    v = vaga(titulo="ANALISTA DE DADOS PL, HÍBRIDA - VALINHOS/SP.", modalidade="hybrid", cidade="São Paulo")
    assert filtro_previo(v, REGRAS) == "presencial/híbrido fora das cidades aceitas"
    r = pontuar(v, completo(modalidade="hybrid"), REGRAS)
    assert r == Resultado(0, "descartar", "presencial/híbrido fora das cidades aceitas")
    ok = vaga(titulo="Analista de Dados Jr - São Paulo/SP", modalidade="hybrid", cidade="Valinhos")
    assert filtro_previo(ok, REGRAS) is None


def test_presencial_so_nas_cidades_de_presencial():
    r = replace(REGRAS, cidades=["São Paulo", "São José dos Campos"], cidades_presencial=["São José dos Campos"])
    motivo = "presencial fora das cidades aceitas para presencial"
    assert filtro_previo(vaga(modalidade="on-site", cidade="Sao Jose dos Campos"), r) is None
    assert filtro_previo(vaga(modalidade="on-site", cidade="São Paulo"), r) == motivo
    assert filtro_previo(vaga(modalidade="on-site", cidade=None), r) == motivo
    assert filtro_previo(vaga(modalidade="hybrid", cidade="São Paulo"), r) is None  # híbrido segue `cidades`
    assert pontuar(vaga(), completo(modalidade="on-site", cidade="São José dos Campos"), r).decisao != "descartar"
    assert pontuar(vaga(), completo(modalidade="on-site", cidade="São Paulo"), r) == Resultado(0, "descartar", motivo)


def test_cidade_base_ignora_area_e_regiao():
    from agente.nota import cidade_base
    for local in ("Greater Sao Paulo Area", "São Paulo e Região", "Região Metropolitana de São Paulo", "SAO PAULO"):
        assert cidade_base(local) == "sao paulo", local


def test_linkedin_sem_modalidade_fora_das_cidades_descarta():
    r = replace(REGRAS, cidades=["São Paulo", "Campinas"])
    li = dict(fonte="linkedin", id_fonte="9", url="https://www.linkedin.com/jobs/view/9", destino="desconhecido")
    sem_mod = completo(modalidade=None)
    fora = pontuar(vaga(cidade="Vitória", **li), sem_mod, r)
    assert fora == Resultado(0, "descartar", "modalidade não informada e cidade fora das aceitas (Vitória)")
    assert pontuar(vaga(cidade="Greater Sao Paulo Area", **li), sem_mod, r).decisao != "descartar"
    assert pontuar(vaga(cidade=None, **li), sem_mod, r).decisao != "descartar"           # local "Brasil"
    assert pontuar(vaga(cidade="Vitória", **li), completo(modalidade="remote"), r).decisao != "descartar"
    assert pontuar(vaga(cidade="Vitória"), sem_mod, r).decisao != "descartar"            # Gupy: regra não se aplica


def test_hibrido_na_grande_sao_paulo_passa():
    r = replace(REGRAS, cidades=["São Paulo"])
    assert filtro_previo(vaga(modalidade="hybrid", cidade="Greater Sao Paulo Area"), r) is None


def test_experiencia_obrigatoria_nao_coberta_descarta():
    exp = Requisito(texto="3 anos em engenharia de dados", obrigatorio=True, cobertura="nao",
                    habilidade_id=None, experiencia=True)
    a = completo()
    a.requisitos = a.requisitos + [exp]
    assert pontuar(vaga(), a, REGRAS) == Resultado(
        0, "descartar", "exige experiência que o perfil não tem: 3 anos em engenharia de dados")
    exp.obrigatorio = False  # desejável: só pesa na nota
    assert pontuar(vaga(), a, REGRAS).decisao != "descartar"
    exp.obrigatorio, exp.cobertura, exp.habilidade_id = True, "parcial", "php"  # tem parte: não descarta
    assert pontuar(vaga(), a, REGRAS).decisao != "descartar"
