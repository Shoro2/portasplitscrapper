# PortaSplit Monitor

PoC zur Überwachung, ob die **Midea PortaSplit Cool** bei toom tatsächlich in den Warenkorb gelegt werden kann.

## PoC-Ziel

Die Produktseite kann eine Markt-Verfügbarkeit anzeigen, obwohl der Klick auf **In den Warenkorb** aktuell mit der Meldung **„Guter Geschmack spricht sich rum! Leider ist dieser Artikel nicht mehr verfügbar.“** endet. Dieses Tool automatisiert genau diesen Bestellbutton-Test:

1. Produktseite öffnen.
2. Cookie-Banner bestmöglich schließen.
3. **In den Warenkorb** klicken.
4. Ergebnis klassifizieren:
   - `unavailable`: Nicht-verfügbar-Fehler wurde erkannt.
   - `available`: Warenkorb-Seite oder Warenkorb-Bestätigung wurde erkannt.
   - `unknown`: UI hat sich unerwartet verhalten.
5. Optional Alarm auslösen, sobald `available` erkannt wird.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
python -m playwright install chromium
```

## Nutzung

Einmaliger Check gegen die toom-PoC-URL:

```bash
portasplit-monitor --screenshot artifacts/toom.png
```

Mit Alarm auf stdout, sobald das Gerät im Warenkorb landet:

```bash
portasplit-monitor --alert-on-available
```

Mit Webhook-Alarm:

```bash
PORTASPLIT_WEBHOOK_URL="https://example.invalid/webhook" portasplit-monitor --alert-on-available
```

Von `braucheklima.de` gemeldete Händler mit verfügbarer PortaSplit Cool listen:

```bash
portasplit-monitor --list-braucheklima-cool
```

Exit-Codes:

- `0`: aktuell nicht bestellbar / erwarteter Negativfall
- `1`: unbekannter Zustand, manuelle Prüfung nötig
- `2`: bestellbar, Alarmfall

## Cron-Beispiel

```cron
*/5 * * * * cd /path/to/portasplitscrapper && . .venv/bin/activate && portasplit-monitor --alert-on-available --screenshot artifacts/latest.png >> artifacts/monitor.log 2>&1
```

## Plan: fertige App

### Phase 1: stabiler toom-PoC

- Selektoren und Erfolg-/Fehler-Erkennung mit echten Screenshots härten.
- Diagnose-Artefakte speichern: Screenshot, URL nach Klick, erkannte Texte, Zeitstempel.
- Retry mit Backoff ergänzen, damit temporäre Frontend-/Netzwerkfehler nicht sofort Alarm auslösen.
- Alarmkanäle ausbauen: Telegram, Discord, E-Mail oder ntfy.

### Phase 2: braucheklima.de als Händlerquelle

- Aktuell öffentliche `braucheklima.de`-Daten als Händlerquelle verwenden; falls eine stabile JSON-API identifiziert wird, nur den Fetcher austauschen.
- Händler extrahieren, die die Cool-Variante als verfügbar melden; dafür existiert im PoC bereits `--list-braucheklima-cool`.
- Händlerdaten normalisieren: Name, Produkt-URL, Markt/PLZ, Verfügbarkeitsstatus, Quelle, Aktualisierungszeit.
- Nur Händler mit positiver Verfügbarkeit in die teurere Browser-Bestellprobe schicken.

### Phase 3: Händleradapter

- Adapter-Interface bauen, z. B. `DealerAdapter.check_cart_add(target) -> CheckResult`.
- Pro Händler eigene Selektoren, Warenkorb-Erfolgssignale und Nicht-verfügbar-Signale pflegen.
- Parallelisierung mit Rate-Limit, damit Händlerseiten nicht unnötig belastet werden.
- Konfigurierbare Prüfintervalle pro Händler und globale Cooldown-Regeln gegen Alarm-Spam.

### Phase 4: persistente App

- Kleine SQLite-Datenbank für Checks, Statuswechsel und Alarmhistorie.
- Web-Dashboard oder TUI mit aktuellem Status je Händler.
- Dockerfile plus systemd/cron/Docker-Compose Deployment.
- Healthcheck und Metriken für Langzeitbetrieb.

### Phase 5: Qualität und Betrieb

- Unit-Tests für Klassifizierungslogik und Händler-Normalisierung.
- Playwright-Smoke-Tests gegen gespeicherte HTML-Fixtures.
- Logging mit strukturiertem JSON.
- Rechtlich/operativ: moderate Frequenz, User-Agent, robots/AGB prüfen, keine echten Käufe auslösen.
