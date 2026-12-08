import pytest

from data_pilot.dados import carregar


@pytest.fixture
def vendas(tmp_path):
    caminho = tmp_path / "vendas.csv"
    caminho.write_text(
        "pedido_id;data;cliente;produto;categoria;cidade;quantidade;preco_unitario;status\n"
        "01;2025-10-31;Ana;Fone;Eletrônicos;Recife;2;15,10;Concluído\n"
        "02;01/11/2025;Lu;Mouse;Eletrônicos;Curitiba;1;20,00; CONCLUIDO \n"
        "02;2025-11-01;Lu;Cabo;Eletrônicos;Curitiba;2;5,00;Concluído\n"
        "03;2025-11-30;Lu;Garrafa;Casa;Recife;1;17,30;Concluído\n"
        "04;2025-11-30;Ana;Garrafa;Casa;Recife;1;90,00;Cancelado\n"
        "04;2025-11-30;Ana;Kit;Casa;Recife;1;90,00;Cancelado\n"
        "05;2025-11-30;;Kit;Casa;;1;75,00;Pendente\n"
        "05;2025-11-30;;Kit;Casa;;1;75,00;PENDENTE\n"
        "06;inválida;Jo;Kit;Casa;Recife;1;45,00;Concluído\n"
        "07;2025-11-30;Jo;Kit;Casa;Recife;1;;Concluído\n",
        encoding="utf-8",
    )
    return carregar(caminho)
