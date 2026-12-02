# Låtsasportföljen

En simulerad aktieportfölj som startar med **100 000 fiktiva kronor**. Den köper och säljer svenska och amerikanska
aktier till **riktiga kurser**, men med låtsaspengar. Ingen koppling finns till någon bank eller mäklare.

Programmet körs automatiskt **varje vardagskväll** på GitHubs datorer. Din dator behöver inte vara igång.

## Var ser jag resultatet?

Rapporten är en webbsida:

**https://marcusgrums-collab.github.io/latsasportfolj/**

Tips: spara den som bokmärke, eller lägg den på hemskärmen i mobilen.

På sidan finns:
- portföljens värde idag och avkastningen sedan start
- dagens köp och försäljningar, med förklaring
- största vinnare och förlorare
- en graf där portföljen jämförs med index
- länk till **det historiska testet**, som visar hur strategin hade gått de senaste 5 åren

## Strategin på en minut

**Momentum:** aktier som har gått bra det senaste året brukar fortsätta gå bra en tid till.

1. En gång i månaden rangordnas cirka 180 aktier (Stockholm Large Cap + de största i USA) efter hur mycket de
   stigit senaste 12 månaderna. Den senaste månaden räknas inte.
2. Portföljen köper cirka 15 av de starkaste, men bara sådana som är i en uppåtgående trend.
3. Om en av börserna (Stockholm eller USA) går nedåt köps inget nytt där. Det andra landet får då fylla hela
   portföljen. Bara om båda börserna går nedåt blir pengarna liggande som kassa.
4. **Riskregler:** max 10 % i en aktie, max 30 % i en bransch, max 70 % i ett land (när båda börserna går uppåt),
   alltid minst 3 % kassa.
5. **Förlorare säljs vid månadsgenomgången:** när en aktie fallit under sitt 200-dagarssnitt, gått ner på ett år
   eller tappat i styrka jämfört med de andra. Någon daglig stop-loss används inte. I det historiska testet
   sålde den alltför ofta aktier precis innan de vände upp igen.
6. Beslut fattas på kvällen och genomförs nästa börsdag till öppningskursen.

**Avgifter som hos Avanza/Nordnet (Mini):** courtage 0,25 % (minst 1 kr, eller minst 1 dollar för USA-aktier) och
valutaväxling 0,25 % åt båda hållen. Dessutom räknar programmet med ett något sämre pris vid varje affär
(spread). Amerikanska utdelningar beskattas med 15 %.

## Vanliga frågor

**Hur ändrar jag inställningarna, t.ex. risknivån?**
1. Öppna filen `installningar.yaml` här på GitHub.
2. Klicka på pennan (✏️) uppe till höger.
3. Ändra värdet, t.ex. `risknivå: försiktig`.
4. Klicka på den gröna knappen **Commit changes…** och sedan **Commit changes** igen.

Det historiska testet körs då om automatiskt inom några minuter. Den riktiga portföljen följer de nya reglerna
från nästa kväll.

**Hur kör jag programmet direkt, utan att vänta till kvällen?**
Gå till fliken **Actions**, välj **Daglig körning** i listan till vänster, klicka på **Run workflow** och sedan på
den gröna knappen. Efter några minuter är rapporten uppdaterad.

**Vad händer om en körning missas?**
Inget går sönder. Nästa körning tar igen alla missade börsdagar i rätt ordning.

**Vad händer om Yahoo Finance inte svarar?**
Rapporten visar en gul ruta om det, och nästa körning tar igen dagen.

**Hur vet jag att räkningen stämmer?**
Före varje körning går 21 automatiska kontroller. De kontrollerar bland annat att kassan går att räkna fram
igen öre för öre och att programmet aldrig använder framtida kurser. Om någon kontroll misslyckas görs ingen
körning, och GitHub skickar ett mejl till dig.

**Hur startar jag om portföljen från noll?**
Radera filen `data/tillstand.json` (öppna den, klicka på de tre prickarna ⋯ och välj **Delete file**). Nästa
körning startar en ny portfölj med startkapitalet från inställningarna.

## Ärlighet

- Det historiska testet använder bolag som är stora **idag**. Bolag som gick dåligt och försvann ur listan saknas,
  så testet ser troligen något bättre ut än verkligheten hade blivit.
- Index jämförs helt utan avgifter.
- Skatt på ISK (schablonskatt) räknas inte med.
- Kursdata kommer från Yahoo Finance. Det är gratis och brukar vara pålitligt, men det är ingen officiell källa.
- Detta är en simulering och inga råd om att köpa eller sälja värdepapper.

## För den nyfikne: filerna

| Fil | Vad den gör |
|---|---|
| `installningar.yaml` | Dina inställningar, med förklaringar |
| `kor.py` | Startar den dagliga körningen |
| `portfolj/` | Själva programmet (strategi, avgifter, bokföring, rapport) |
| `tester/` | De automatiska kontrollerna |
| `data/tillstand.json` | Portföljens minne: innehav, affärer, beslut och värde varje dag |
| `docs/` | Webbsidorna som du läser |
| `.github/workflows/` | Schemat för den automatiska körningen |
