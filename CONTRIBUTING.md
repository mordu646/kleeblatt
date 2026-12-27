# Contributing

🇩🇪 [Deutsch](#mithelfen)

Thanks for wanting to help with Kleeblatt! English and German are both fine.

- **Found a bug or have an idea?** Open an [issue](https://github.com/mordu646/kleeblatt/issues/new/choose). The form asks for everything I need.
- **Security problem?** Please report it privately, see [SECURITY.md](SECURITY.md).
- **Want to change something?** Small fixes can go straight into a pull request. For anything bigger, please open an issue first, so you don't work for nothing.

## Pull requests

- One topic per pull request, with a sentence on what changes and why.
- Try it without servers: `python3 -m kleeblatt --demo`. Run `LANG=de_DE.UTF-8 python3 -m unittest discover -s tests` before you open a pull request; GitHub runs it too. Interface texts are German in the code and need an English translation in `kleeblatt/i18n.py`; a test checks that none is missing.
- If the usage changes, update both `README.md` and `README.de.md`.
- If users will notice the change, add a line under "Unreleased" at the top of [CHANGELOG.md](CHANGELOG.md). Create that section if it is missing.

Your contribution is published under the license of this project ([MIT](LICENSE)).

## Mithelfen

Schön, dass du bei Kleeblatt mithelfen willst! Deutsch und Englisch sind beide in Ordnung.

- **Fehler gefunden oder eine Idee?** Öffne ein [Issue](https://github.com/mordu646/kleeblatt/issues/new/choose). Das Formular fragt alles Nötige ab.
- **Sicherheitslücke?** Bitte vertraulich melden, siehe [SECURITY.md](SECURITY.md).
- **Du willst etwas ändern?** Kleine Korrekturen gern direkt als Pull Request. Bei Größerem bitte zuerst ein Issue öffnen, damit du dir keine Arbeit umsonst machst.

### Pull Requests

- Ein Thema pro Pull Request, mit einem Satz dazu, was sich ändert und warum.
- Ohne Server ausprobieren: `python3 -m kleeblatt --demo`. Vor einem Pull Request bitte `LANG=de_DE.UTF-8 python3 -m unittest discover -s tests` ausführen, GitHub macht das ebenfalls. Texte der Oberfläche stehen auf Deutsch im Code und brauchen eine englische Übersetzung in `kleeblatt/i18n.py`. Ein Test prüft, dass keine fehlt.
- Ändert sich die Bedienung, bitte `README.md` und `README.de.md` anpassen.
- Merken Nutzer etwas von der Änderung, bitte oben in [CHANGELOG.md](CHANGELOG.md) eine Zeile unter „Unreleased“ ergänzen. Fehlt der Abschnitt, leg ihn an.

Dein Beitrag erscheint unter der Lizenz dieses Projekts ([MIT](LICENSE)).
