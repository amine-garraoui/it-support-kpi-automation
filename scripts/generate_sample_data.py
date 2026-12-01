"""
Generate synthetic helpdesk exports in data/sample/.

All names, logins, emails and tickets are fake. The files use the same
column layout as a typical helpdesk export (French headers, ';' separator,
dd/mm/YYYY HH:MM:SS dates, resolution delay as H:MM), so the whole pipeline
can be demonstrated without any real company data.

Usage:
    python scripts/generate_sample_data.py --months 6 --seed 42
"""

from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timedelta
from pathlib import Path
import random

import pandas as pd

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "sample"

FIRST_NAMES = ["Alice", "Bob", "Chloe", "David", "Emma", "Farid", "Gina", "Hugo", "Ines", "Jules",
               "Karim", "Lina", "Marc", "Nora", "Omar", "Paula", "Rami", "Sara", "Tom", "Yasmine"]
LAST_NAMES = ["DUPONT", "DURAND", "LEROY", "GARCIA", "FOURNIER", "LAMBERT", "FONTAINE", "CHEVALIER",
              "ROBIN", "MASSON", "SANCHEZ", "MULLER", "HENRY", "PERRIN", "MOREL", "GIRARD"]
# Directors must match DIRECTEUR_POLE in core/transformation.py
DIRECTORS = ["BERNARD, Lucas", "PETIT, Hugo", "ROUX, Emma", "MOREAU, Leo",
             "SIMON, Chloe", "LAURENT, Nina", "MARTIN, Paul"]
SITES = {"Region/Alpha": ("Alpha", "A"), "Region/Beta": ("Beta", "B"), "Region/Gamma": ("Gamma", "C")}
SITE_WEIGHTS = [0.55, 0.30, 0.15]
SUBJECTS = {
    "PC accessoires": 0.18, "Hub USB": 0.06, "Masterisation d'un poste": 0.10,
    "Installation reseau ou telephone fixe": 0.08, "Acces application": 0.14,
    "Reinitialisation mot de passe": 0.16, "Messagerie": 0.10, "Imprimante": 0.08,
    "Logiciel - installation": 0.10,
}
GROUPS = ["G_IT_DESKTOP", "G_IT_NETWORK", "G_IT_INFRA", "G_IT_APPS"]
FONCTIONS = ["Ingenieur.e developpement", "Chef.fe de projet", "Technicien.ne support",
             "Analyste qualite", "Assistant.e RH", "Responsable achats"]

TICKET_COLUMNS = [
    "N° ticket", "Bénéficiaire", "Bénéficiaire ID", "Enregistré le", "Date de résolution", "Sujet",
    "Priorité", "E_REPONSES", "Description", "Bénéficiaire : Niveau de VIP",
    "Bénéficiaire : Localisation", "GROUP_$lng", "Groupe courant", "Résolu par (groupe)",
    "Résolu par (intervenant)", "GROUP_$lng", "Meta Statut", "Délai de résolution (min)",
    "Statut ticket", "Workflow",
]


def _fmt(dt: datetime | None) -> str:
    return dt.strftime("%d/%m/%Y %H:%M:%S") if dt else ""


def _delay(minutes: int) -> str:
    return f"{minutes // 60}:{minutes % 60:02d}"


def _employees(rng: random.Random, n: int) -> pd.DataFrame:
    rows, seen = [], set()
    while len(rows) < n:
        name = f"{rng.choice(LAST_NAMES)}, {rng.choice(FIRST_NAMES)}"
        if name in seen:
            continue
        seen.add(name)
        site = rng.choices(list(SITES), SITE_WEIGHTS)[0]
        login = f"u{100000 + len(rows)}"
        rows.append({
            "Nom": name, "Login": login, "Niveau de VIP": "", "Profil": "P_Utilisateur",
            "Courriel": f"{login}@example.com", "Téléphone": "", "Portable": "",
            "Fonction": rng.choice(FONCTIONS), "Entité": "-", "Localisation (dernier niveau)": SITES[site][0],
            "Department": " -", "Bureau": " -", "Manager": rng.choice(DIRECTORS), "Directeur": rng.choice(DIRECTORS),
            "Fin du contrat": "",
        })
    return pd.DataFrame(rows)


def generate(months: int, seed: int, end: datetime) -> None:
    rng = random.Random(seed)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    employees = _employees(rng, 150)
    agents = [f"{rng.choice(LAST_NAMES)}, {rng.choice(FIRST_NAMES)}" for _ in range(8)]

    start = (end.replace(day=1) - timedelta(days=31 * (months - 1))).replace(day=1)
    tickets, survey = [], []
    day, counter = start, 0
    while day <= end:
        if day.weekday() < 5:
            for _ in range(rng.randint(8, 18)):
                counter += 1
                emp = employees.sample(1, random_state=rng.randint(0, 10**6)).iloc[0]
                site = next(k for k, v in SITES.items() if v[0] == emp["Localisation (dernier niveau)"])
                subject = rng.choices(list(SUBJECTS), list(SUBJECTS.values()))[0]
                opened = day.replace(hour=rng.randint(8, 17), minute=rng.randint(0, 59), second=rng.randint(0, 59))
                minutes = int(rng.lognormvariate(7.2, 1.0))  # median ~22h, long tail
                closed = opened + timedelta(minutes=minutes)
                is_closed = closed <= end and rng.random() > 0.05
                group = f"{rng.choice(GROUPS)}_{SITES[site][1]}"
                agent = rng.choice(agents) if is_closed else ""
                tickets.append([
                    f"S{opened:%y%m%d}_{counter:04d}", emp["Nom"], emp["Login"], _fmt(opened),
                    _fmt(closed) if is_closed else "", subject, str(rng.choice([2, 3, 3, 3, 4])),
                    f"1 x {subject}", "", "", site, group, "" if is_closed else group,
                    group if is_closed else "", agent, group,
                    "Terminé" if is_closed else rng.choice(["En cours de traitement", "Ouvert"]),
                    _delay(minutes) if is_closed else "0:00",
                    "Clôturé" if is_closed else "Redirigé", "WF_REQ_GENERIC_V1",
                ])
                if is_closed and rng.random() < 0.18:
                    note = lambda: f"{rng.choices([1, 2, 3, 4, 5], [1, 2, 5, 25, 67])[0]},00"
                    survey.append({
                        "N° ticket": tickets[-1][0], "Date de création": _fmt(closed + timedelta(hours=2)),
                        "Résolu par (groupe)": group, "Date de résolution": _fmt(closed),
                        "Résolu par (intervenant)": agent, "Sujet": subject,
                        "Satisfaction de traitement": note(), "Communication des opérateurs": note(),
                        "Satisfaction du temps de traitement": note(), "Commentaire enquête": "",
                    })
        day += timedelta(days=1)

    pd.DataFrame(tickets, columns=TICKET_COLUMNS).to_csv(
        OUT_DIR / "tickets.csv", sep=";", index=False, encoding="utf-8-sig")
    pd.DataFrame(survey).to_csv(
        OUT_DIR / "survey.csv.gz", sep=";", index=False, encoding="utf-8-sig", compression="gzip")
    employees.to_csv(
        OUT_DIR / "employees.csv.gz", sep=";", index=False, encoding="utf-8-sig", compression="gzip")
    print(f"{len(tickets)} tickets, {len(survey)} survey answers, {len(employees)} employees -> {OUT_DIR}")


if __name__ == "__main__":
    parser = ArgumentParser(description="Generate synthetic helpdesk data.")
    parser.add_argument("--months", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--end", default="2026-06-30", help="Last day of generated data (YYYY-MM-DD)")
    args = parser.parse_args()
    generate(args.months, args.seed, datetime.fromisoformat(args.end))
