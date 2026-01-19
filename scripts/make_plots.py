import argparse
import os
import requests
import matplotlib.pyplot as plt


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://localhost:8000", help="Base URL backend")
    p.add_argument("--days", type=int, default=90, help="Giorni da analizzare (default 90)")
    p.add_argument("--outdir", default="output", help="Cartella output immagini")
    # ✅ login automatico (staff)
    p.add_argument("--email", required=True, help="Email utente staff")
    p.add_argument("--password", required=True, help="Password utente staff")
    return p.parse_args()


def login_and_get_token(base_url: str, email: str, password: str) -> str:
    url = f"{base_url}/auth/login"
    r = requests.post(url, json={"email": email, "password": password})
    r.raise_for_status()
    data = r.json()
    token = data.get("access_token")
    if not token:
        raise RuntimeError("Token mancante nella risposta /auth/login")
    return token


def plot_by_hour(by_hour: dict, outpath: str):
    plt.figure()
    if not by_hour:
        plt.title("Prenotazioni per fascia oraria (nessun dato)")
        plt.tight_layout()
        plt.savefig(outpath, dpi=200)
        plt.close()
        return

    hours = sorted([int(k) for k in by_hour.keys()])
    counts = [by_hour[str(h)] for h in hours]

    plt.bar(hours, counts)
    plt.title("Prenotazioni per fascia oraria")
    plt.xlabel("Ora del giorno")
    plt.ylabel("Numero prenotazioni")
    plt.xticks(hours)
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def plot_by_weekday(by_weekday: dict, outpath: str):
    plt.figure()
    if not by_weekday:
        plt.title("Prenotazioni per giorno della settimana (nessun dato)")
        plt.tight_layout()
        plt.savefig(outpath, dpi=200)
        plt.close()
        return

    labels = list(by_weekday.keys())
    values = [by_weekday[k] for k in labels]

    plt.bar(labels, values)
    plt.title("Prenotazioni per giorno della settimana")
    plt.xlabel("Giorno")
    plt.ylabel("Numero prenotazioni")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def plot_trend_by_day(by_day: dict, outpath: str):
    plt.figure()
    if not by_day:
        plt.title("Trend prenotazioni (nessun dato)")
        plt.tight_layout()
        plt.savefig(outpath, dpi=200)
        plt.close()
        return

    dates = list(by_day.keys())
    values = [by_day[d] for d in dates]

    plt.plot(dates, values, marker="o", linewidth=1)
    plt.title("Trend prenotazioni (ultimi 90 giorni)")
    plt.xlabel("Data")
    plt.ylabel("Numero prenotazioni")

    step = max(1, len(dates) // 12)
    plt.xticks(
        range(0, len(dates), step),
        [dates[i] for i in range(0, len(dates), step)],
        rotation=45,
        ha="right",
    )
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def main():
    args = parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    # ✅ 1) login staff
    token = login_and_get_token(args.base_url, args.email, args.password)

    # ✅ 2) chiama analytics con Bearer token
    url = f"{args.base_url}/analytics/summary"
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(url, params={"days": args.days}, headers=headers)
    r.raise_for_status()
    data = r.json()

    # ✅ 3) plots
    plot_by_hour(data.get("by_hour", {}), os.path.join(args.outdir, "01_by_hour.png"))
    plot_by_weekday(data.get("by_weekday", {}), os.path.join(args.outdir, "02_by_weekday.png"))
    plot_trend_by_day(data.get("by_day", {}), os.path.join(args.outdir, "03_trend_by_day.png"))

    print("OK! Grafici generati in:", os.path.abspath(args.outdir))
    print(" - 01_by_hour.png")
    print(" - 02_by_weekday.png")
    print(" - 03_trend_by_day.png")


if __name__ == "__main__":
    main()
