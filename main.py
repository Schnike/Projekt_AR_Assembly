import beamer
import beamer_mapper
import qr_reader
# import hand_tracking  # später: Schritt per Geste bestätigen

# ---------------------------------------------------------------------------
# Testdaten: QR-Code-Text -> Name der Variante + Liste der Arbeitsschritte
# ---------------------------------------------------------------------------
VARIANTEN = {
    "Produkt_Spielzeugauto_Variation_01": {
        "name": "Spielzeugauto – Variation 01",
        "schritte": [
            "Schritt 1: Chassis auf die Werkbank legen",
            "Schritt 2: Räder montieren",
            "Schritt 3: Karosserie aufsetzen",
        ],
    },
    "Produkt_Spielzeugauto_Variation_02": {
        "name": "Spielzeugauto – Variation 02",
        "schritte": [
            "Schritt 1: Chassis auf die Werkbank legen",
            "Schritt 2: Große Räder montieren",
            "Schritt 3: Spoiler anbringen",
        ],
    },
    "Produkt_Spielzeugauto_Variation_03": {
        "name": "Spielzeugauto – Variation 03",
        "schritte": [
            "Schritt 1: Chassis auf die Werkbank legen",
            "Schritt 2: Räder montieren",
            "Schritt 3: Dachträger anbringen",
        ],
    },
}


def main():
    qr_text = qr_reader.read_qr_code()
    if not isinstance(qr_text, str):
        return

    # Spezialfall: Strg+D im QR-Reader (oder ein QR-Code mit dem Text "BeamerMapper")
    if qr_text == qr_reader.BEAMER_MAPPER:
        beamer_mapper.BeamerMapper().run()
        return

    variante = VARIANTEN.get(qr_text)
    if variante is None:
        print("Unbekannter QR-Code:", qr_text)
        return

    beamer.Beamer(variante).run()


if __name__ == "__main__":
    main()
