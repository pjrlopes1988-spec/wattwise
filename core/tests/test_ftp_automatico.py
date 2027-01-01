"""FTP automático: aplicar propostas aceites e descidas sem resposta (D-107)."""
from datetime import date

from cenarios import CENARIOS, HOJE
from ww.config import carregar
from ww.perfil import aplicar_ftp, completar, ftp_em_vigor

CFG = carregar()


def test_aplicar_ftp_guarda_historico_com_a_fonte():
    a = completar(CENARIOS["avancado_com_tudo_ftp"], HOJE, CFG)
    d = date(2027, 2, 1)
    b = aplicar_ftp(a, 287.4, d, "eftp")
    assert b.ftp.valor == 287 and b.ftp.fonte == "eftp"
    assert b.historico_ftp[-1].data == d and b.historico_ftp[-1].fonte == "eftp"
    assert ftp_em_vigor(b, d) == 287 and ftp_em_vigor(b, date(2027, 1, 31)) == ftp_em_vigor(a, date(2027, 1, 31))
