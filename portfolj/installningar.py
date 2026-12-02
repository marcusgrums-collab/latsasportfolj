"""Läser installningar.yaml och kontrollerar att värdena är rimliga."""
from dataclasses import dataclass, asdict
from pathlib import Path

import yaml

RISKNIVAER = {
    "försiktig": dict(antal_aktier=20, stop_loss_procent=12, minsta_kassa_procent=5,
                      max_andel_per_aktie_procent=7, max_andel_per_bransch_procent=25,
                      max_andel_per_land_procent=70),
    "mellan": dict(antal_aktier=15, stop_loss_procent=15, minsta_kassa_procent=3,
                   max_andel_per_aktie_procent=10, max_andel_per_bransch_procent=30,
                   max_andel_per_land_procent=70),
    "offensiv": dict(antal_aktier=10, stop_loss_procent=20, minsta_kassa_procent=2,
                     max_andel_per_aktie_procent=10, max_andel_per_bransch_procent=40,
                     max_andel_per_land_procent=80),
}


class FelIInstallningar(Exception):
    pass


@dataclass
class Installningar:
    startkapital: float = 100000
    risknivå: str = "mellan"
    jämförelse_andel_sverige: float = 0.5
    courtage_procent: float = 0.25
    courtage_minst_kr: float = 1
    courtage_usa_minst_dollar: float = 1
    valutaavgift_procent: float = 0.25
    spread_sverige_procent: float = 0.10
    spread_usa_procent: float = 0.05
    kallskatt_usa_procent: float = 15
    historiskt_test_ar: int = 5
    antal_aktier: int = 15
    stop_loss_procent: float = 15
    minsta_kassa_procent: float = 3
    max_andel_per_aktie_procent: float = 10
    max_andel_per_bransch_procent: float = 30
    max_andel_per_land_procent: float = 70
    marknadsfilter: str = "per_land"   # "per_land" eller "hela"

    # Fasta regler (inte i filen, men samlade här)
    momentum_dagar: int = 252        # ca 12 månader börsdagar
    hoppa_over_dagar: int = 21       # senaste månaden räknas inte
    trend_dagar: int = 200           # 200-dagars glidande medelvärde
    behall_om_rank_inom: int = 2     # behåll innehav som ligger bland de 2×N bästa
    karens_dagar: int = 30           # ingen återköp efter stop-loss inom så många dagar
    overvikt_marginal_procent: float = 1.0  # trimma först när aktien är 1 %-enhet över gränsen
    order_giltig_dagar: int = 5      # köporder som inte kunnat göras stryks efter så här många dagar

    @property
    def mal_vikt(self):
        """Andel av portföljen som varje nyköp siktar på."""
        return min(self.max_andel_per_aktie_procent / 100,
                   (1 - self.minsta_kassa_procent / 100) / self.antal_aktier)

    def som_dict(self):
        return asdict(self)


def las_installningar(sokvag="installningar.yaml") -> Installningar:
    p = Path(sokvag)
    data = {}
    if p.exists():
        try:
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            raise FelIInstallningar(f"Inställningsfilen går inte att läsa. Kontrollera stavning och kolon. ({e})")
    return skapa_installningar(data)


def skapa_installningar(data: dict) -> Installningar:
    niva = str(data.get("risknivå", "mellan") or "mellan").strip().lower()
    niva = {"forsiktig": "försiktig"}.get(niva, niva)
    if niva not in RISKNIVAER:
        raise FelIInstallningar(f"risknivå måste vara försiktig, mellan eller offensiv (inte '{niva}').")
    varden = dict(RISKNIVAER[niva])
    varden["risknivå"] = niva
    fält = set(Installningar.__dataclass_fields__)
    for nyckel, v in data.items():
        if nyckel == "risknivå" or v is None:
            continue
        if nyckel == "marknadsfilter":
            v = str(v).strip().lower().replace(" ", "_")
            if v not in ("per_land", "hela"):
                raise FelIInstallningar("marknadsfilter måste vara per_land eller hela.")
            varden[nyckel] = v
            continue
        if nyckel not in fält:
            raise FelIInstallningar(f"Okänd inställning '{nyckel}'. Kontrollera stavningen.")
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            raise FelIInstallningar(f"'{nyckel}' måste vara ett tal (fick '{v}').")
        varden[nyckel] = v
    cfg = Installningar(**varden)
    cfg.antal_aktier = int(cfg.antal_aktier)
    cfg.historiskt_test_ar = int(cfg.historiskt_test_ar)
    _kontrollera(cfg)
    return cfg


def _kontrollera(c: Installningar):
    def krav(villkor, text):
        if not villkor:
            raise FelIInstallningar(text)
    krav(c.startkapital >= 10000, "startkapital bör vara minst 10 000 kr.")
    krav(0 <= c.jämförelse_andel_sverige <= 1, "jämförelse_andel_sverige måste vara mellan 0 och 1.")
    krav(3 <= c.antal_aktier <= 40, "antal_aktier måste vara mellan 3 och 40.")
    krav(c.stop_loss_procent == 0 or 1 <= c.stop_loss_procent <= 60,
         "stop_loss_procent måste vara 0 (ingen stop-loss) eller mellan 1 och 60.")
    krav(0 < c.minsta_kassa_procent < 50, "minsta_kassa_procent måste vara mellan 0 och 50.")
    krav(1 <= c.max_andel_per_aktie_procent <= 10,
         "max_andel_per_aktie_procent får vara högst 10 (det är en av grundreglerna).")
    krav(5 <= c.max_andel_per_bransch_procent <= 100, "max_andel_per_bransch_procent måste vara 5–100.")
    krav(50 <= c.max_andel_per_land_procent <= 100, "max_andel_per_land_procent måste vara 50–100.")
    for f in ("courtage_procent", "courtage_minst_kr", "courtage_usa_minst_dollar", "valutaavgift_procent",
              "spread_sverige_procent", "spread_usa_procent", "kallskatt_usa_procent"):
        krav(0 <= getattr(c, f) <= 50, f"{f} måste vara 0 eller större (och rimligt).")
    krav(1 <= c.historiskt_test_ar <= 15, "historiskt_test_ar måste vara 1–15.")
