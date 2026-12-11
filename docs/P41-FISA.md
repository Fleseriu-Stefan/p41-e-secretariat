P41 · E-secretariat: cereri, adeverințe, eligibilitate la burse

Categoria C · Universitate · Dificultate ★★★ · Efort estimat ~32h ·
Runda 2 · 1 student

Pe scurt: portal de cereri pentru secretariatul facultății tale: tipuri
de cereri cu formulare și workflow (adeverințe, reexaminări, burse,
echivalări), generarea documentelor numerotate, termene în zile
lucrătoare și verificarea automată a eligibilității la burse din
situația școlară.

+-----------------------------------------------------------------------+
| 🧑 Input uman obligatoriu                                             |
|                                                                       |
| Facultatea ta. Interviu cu secretariatul (sau cu un student care a    |
| trecut prin 5 cereri): ce tipuri de cereri există, ce formulare se    |
| completează, cine aprobă, cât durează, ce se greșește des. Obții      |
| formularele reale (adeverință de student, cerere de reexaminare,      |
| cerere de bursă) și regulamentul real de burse (criterii, praguri,    |
| documente). Minim 10 colegi folosesc portalul pentru o cerere reală   |
| sau simulată. INTERVIEW.md + FORMS.md + PILOT.md.                     |
+=======================================================================+
+-----------------------------------------------------------------------+

Context real

Pentru o adeverință de student stai la coadă marți între 10 și 12.
Cererea de bursă are 6 documente și nimeni nu știe dacă se califică până
nu iese lista. Secretariatul răspunde la aceleași 5 întrebări de 400 de
ori.

Cerințe funcționale (must)

-   Catalog de tipuri de cereri, fiecare cu formular configurabil
      (câmpuri, documente atașate, validări) și workflow (cine aprobă,
      în ce ordine, termen).

-   Studentul depune cereri, urmărește statusul (depusă → în verificare
      → aprobată / respinsă cu motiv / eliberată), primește notificări;
      istoric complet.

-   Documente generate: adeverințe și decizii ca PDF din șablonul real,
      cu număr de înregistrare secvențial pe tip și an, cod de
      verificare (pagină publică care confirmă că documentul e
      autentic).

-   Termene în zile lucrătoare (calendarul universitar + sărbători
      legale), indicator de depășire, raport de întârzieri pentru
      secretariat.

-   Eligibilitate la burse: situația școlară (import CSV din catalog:
      note, credite, medii) + regulamentul ca reguli; studentul vede
      "ești / nu ești eligibil și de ce", cu lista documentelor;
      secretariatul vede clasamentul și pragurile.

-   Coada de lucru pentru secretariat: cereri de tratat, filtre, acțiuni
      în masă (aprobare a 30 de adeverințe), șabloane de răspuns.

-   Programări la ghișeu pentru ce nu se rezolvă online (sloturi).

-   FAQ cu căutare; roluri: student, secretar, decan / aprobator, admin.

Cerințe tehnice specifice

-   Numerotarea documentelor e secvențială fără goluri și rezistă la
      generări simultane (test).

-   Regulile de eligibilitate sunt date (JSON / tabelă) editabile de
      admin, cu teste pe situații școlare construite manual
      (restanțieri, credite parțiale, medii egale).

-   Documentele generate și atașamentele în object storage, servite doar
      prin URL-uri semnate; verificarea publică nu expune date
      personale.

-   Calculul de zile lucrătoare e o funcție pură testată (inclusiv
      Paștele ortodox și vacanțele din structura anului).

+-----------------------------------------------------------------------+
| 🌀 Twist: regulamentul de burse e plin de excepții                    |
|                                                                       |
| Regulamentul real are praguri de medie, condiții de integralist,      |
| excepții pentru anul I (media de admitere), departajări la egalitate  |
| (credite, apoi o anumită disciplină), categorii cu fonduri separate   |
| (sociale, de merit, de performanță) și plafoane de număr.             |
| Implementezi exact regulamentul facultății tale, cu clasament și      |
| departajare testate pe cazuri reale anonimizate, cu explicația        |
| completă per student ("nu ești eligibil pentru că ai 54 de credite    |
| din 60") și cu posibilitatea secretariatului de a corecta o situație  |
| școlară cu istoric. Cererile au și ele excepții (o reexaminare se     |
| poate depune doar într-un interval, o adeverință pentru un scop anume |
| cere un document în plus); le modelezi ca reguli, nu ca if-uri.       |
+=======================================================================+
+-----------------------------------------------------------------------+

Variabilele tale

-   Facultatea, formularele și regulamentul ei de burse.

-   Tipurile de cereri modelate (minim 5) și workflow-urile lor.

-   Structura anului universitar folosită pentru termene.

+-----------------------------------------------------------------------+
| ✅ Definition of Done                                                 |
|                                                                       |
| -   Minim 5 tipuri de cereri reale sunt pe live; minim 10 colegi au   |
|       depus cereri (PILOT.md).                                        |
|                                                                       |
| -   O adeverință generată e identică în câmpuri cu formularul real și |
|       verificabilă din codul ei.                                      |
|                                                                       |
| -   Eligibilitatea la burse e testată pe minim 8 situații, inclusiv   |
|       departajare la egalitate.                                       |
|                                                                       |
| -   Numerotarea rezistă la generări simultane (test).                 |
|                                                                       |
| -   Secretariatul (sau interlocutorul tău) a validat fluxul;          |
|       feedback-ul e în INTERVIEW.md.                                  |
+=======================================================================+
+-----------------------------------------------------------------------+

La susținere te întrebăm

-   Doi studenți cu media 9.50: cine ia bursa și unde e regula în cod?

-   Cum garantezi că adeverința nr. 127 nu apare de două ori?

-   Ce se întâmplă cu o cerere de reexaminare depusă cu o zi după
      termen, dacă ziua termenului a fost sărbătoare?

