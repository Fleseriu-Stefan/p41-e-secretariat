# Formulare reale folosite în P41

Sursa: formulare primite de la Secretariatul Facultății de Inginerie, ULBS (vezi INTERVIEW.md, interviu din 2026-12-15). Imaginile sunt în `docs/forms/`.

Regulă pentru aplicație: documentele generate sunt **de test**. Fiecare PDF poartă mențiunea „DOCUMENT GENERAT ÎN SCOP DIDACTIC – FĂRĂ VALOARE OFICIALĂ”. Aplicația nu colectează CNP, serie/număr act de identitate sau cont bancar. În formular, aceste câmpuri afișează „se completează la depunerea fizică” (D-045).

## 1. Adeverință de student (Facultatea de Inginerie)

Fișier: `docs/forms/adeverinta-student-facultatea-de-inginerie.jpg`

Câmpuri:

- Număr de înregistrare / dată: `Nr. ____ / ________` (din registrul comun, D-036)
- Numele studentului
- Anul de studii
- Anul universitar (ex. 2026/2027)
- Programul de studiu / specializarea
- Forma de învățământ: „cu frecvență”
- Scopul: „Adeverința se eliberează spre a-i servi la ____”
- Semnături: Decan, Secretar șef (numele sunt configurabile de admin, nu scrise în cod)

Observație: pe pagină sunt două exemplare identice (format A5 pe o foaie A4). Numele pretipărite au fost mascate în copia din proiect.

## 2. Cerere bursă socială — Anexa 1

Fișier: `docs/forms/anexa1-cerere-bursa-sociala.png`

Adresată: Domnului Rector. Antet: Prorector Studenți și Relația cu Comunitatea.

Câmpuri:

- Confirmare secretariat: facultatea, numele și prenumele secretarei, semnătura, data
- Numele studentului, student(ă) la buget
- Facultatea, domeniul / specializarea
- Anul, grupa
- Media, numărul de credite
- CNP, BI/CI seria și nr. (nu se colectează în aplicație)
- Nr. matricol
- Anul universitar pentru care se cere bursa socială
- Declarație pe propria răspundere (falsul în declarații)
- Acord prelucrare date personale
- Data, semnătura

## 3. Cerere bursă de performanță II / specială / sportivă — Anexa 5

Fișier: `docs/forms/anexa5-cerere-bursa-performanta-II-speciala-sportiva.png`

Adresată: Domnului Rector. Modificată prin art. 29 din Hotărârea Senatului nr. 4208 din 29.09.2026.

Câmpuri:

- Numele studentului, facultatea
- Ciclul de studii (licență / master), domeniul, specializarea
- Anul, grupa
- Media, numărul de puncte
- CNP (nu se colectează în aplicație)
- Anul universitar 2026-2027
- Tipul bursei (una sau mai multe bife):
  - bursă de performanță II
  - bursă specială cultural-artistică
  - bursă specială de voluntariat și activități extracurriculare
  - bursă de performanță sportivă
- Declarație pe propria răspundere, acord prelucrare date personale
- Data, semnătura

## 4. Cerere de reexaminare

Nu există formular scris primit. Regula vine din interviu (răspunsul 6, D-040): cererea se poate depune doar dacă disciplina are o dată de examen programată.

## 5. Cerere de echivalare a creditelor

Nu există formular scris primit. Câmpurile din aplicație sunt disciplina, instituția și programul de origine, creditele și nota. Comisia de echivalare analizează cererea (D-041). În configurația Unității 3, fișa disciplinei este obligatorie când disciplina provine de la altă facultate sau universitate. Condiția trebuie confirmată cu secretariatul (Q-012).

## Notă despre bursa de performanță I

Bursa de performanță I nu are cerere: se acordă după clasamentul pe medii (Regulamentul de burse ULBS, Art. 9), întocmit de comisie (interviu, răspunsul 4). În aplicație este partea de twist: eligibilitate + clasament + explicație, validate de comisie.
