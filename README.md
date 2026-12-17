# giessy.com

Zbudowana strona magazynu Giessy (PL i EN). Pliki powstają ze źródeł w projekcie lokalnym (`narzedzia\strona.py`),
a do tego repozytorium trafiają skryptem `narzedzia\publikuj-github.ps1`. Nie edytuj tu plików ręcznie, bo następna publikacja je nadpisze.

Wdrożenie: push na `main` uruchamia `.github/workflows/deploy.yml`, który wgrywa pliki na hosting Cyber_Folks (FTP).
Skrypt `wyslij.php` odbiera zgłoszenia z formularza.
