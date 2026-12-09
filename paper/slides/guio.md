# Guió de la presentació doctoral

Presentació d’uns 20 minuts. Cada apartat correspon a una diapositiva. El manuscrit i el protocol recullen el detall dels càlculs.

## 1. Anàlisi de contingències N−1 i N−2

«Quins elements de la xarxa fan més mal quan cauen sols? I amb quins altres talls es tornen crítics? La pregunta ens obliga a mirar què passa després de desconnectar els elements. Us explicaré per què hem passat a avaluar directament els dobles talls i com els compararem amb els talls simples.»

## 2. Quins elements són més crítics?

En N−1 busquem l’efecte d’un únic tall. Podem veure si separa la xarxa en illes, quanta demanda queda en una illa diferent de la de referència, si el flux convergeix, quines tensions surten de límit i si apareix creixement modal.

En N−2 hi ha 238 companys possibles per element. Volem saber quantes parelles donen problemes, la gravetat del pitjor cas i quin company hi apareix. Un element pot destacar perquè causa un impacte greu tot sol, o perquè el seu tall esdevé greu en algunes combinacions.

## 3. Per què treballem amb dues xarxes?

El 9 és petit i permet provar el recorregut complet, reproduir errors concrets i repetir comprovacions numèriques. El 118 és el del paper i el benchmark. Fem servir el RAW original de 50 Hz. Quan desconnectem un element mantenim les consignes, les impedàncies, els taps i la designació del bus de referència. Així sabem què caracteritza la configuració resultant amb les dades subministrades.

## 4. Quan comptem una parella N−2?

El catàleg respon què obtenim quan dos elements concrets estan fora de servei. Partim de la xarxa original, desactivem els dos elements i resolem la configuració resultant. A i B identifiquen la mateixa parella en qualsevol ordre. Amb 239 elements hi ha 239 talls simples i 239 × 238 / 2 dobles únics. Això dona 28.680 configuracions abans de classificar-les.

Si la pregunta fos què passa quan A cau i B cau un temps després, caldria simular l’estat entre els dos talls. Això seria un estudi de seqüències ordenades. El cas base s’avalua a part.

## 5. Per què comprovem primer la topologia?

Comencem per les components connectades. Si el tall forma més d’una illa, el criteri d’estudi ja assigna fallada. Per als casos connectats resolem el flux de potència equilibrat. Si convergeix, la solució ens serveix de llavor per inicialitzar les equacions EMT. Després capturem la trajectòria i calculem els modes. L’ordre guarda la causa en el punt on apareix i evita gastar temps en etapes que depenen d’un estat que encara no tenim.

## 6. Què mesurem a cada nivell?

A topologia comptem les illes i la demanda nominal que queda fora de l’illa de referència. En els casos connectats comprovem la convergència del flux i mirem si apareixen violacions de tensió noves respecte del cas base. Els límits tèrmics només es poden avaluar si el fitxer els proporciona.

A la fase EMT, una inicialització rebutjada o un càlcul modal sense resultat verificat deixa la qüestió oberta. Si un exponent verificat supera el llindar, identifiquem creixement. El cens estàtic i l’anàlisi modal aporten evidència en etapes diferents.

## 7. Per què vam passar a l’avaluació directa?

El pipeline anterior aplicava una regla per estalviar simulacions. Quan una parella incloïa un N−1 amb fallada confirmada, li assignava aquell diagnòstic per herència. Al 118 hem observat 238 N−1 amb fallada i un de no resolt. Com que qualsevol parella inclou un dels 238, el filtre classificava tots els N−2 com a fallades.

Això mesura la quantitat de feina que estalvia el filtre, però deixa tots els elements empatats en la fracció N−2. Per veure quines parelles passen el càlcul i quines empitjoren el resultat, el cens nou avaluarà cada configuració amb els dos elements fora de servei. Les dades directes ens permetran quantificar on coincideixen el filtre i l’avaluació.

## 8. Com mesurem si una pertorbació creix?

El flux equilibrat ens dona la llavor per inicialitzar el model EMT. Capturar un període a 50 Hz vol dir integrar 20 ms i comprovar que els estats inicial i final s’acosten prou. La tangent consistent representa les pertorbacions compatibles amb les restriccions algebraiques. Floquet mesura com creixen aquestes pertorbacions al cap d’un període. Un multiplicador de mòdul superior a 1 implica creixement en la direcció del mode. Arnoldi cerca el mode amb aplicacions de l’operador i evita reconstruir tota la matriu.

## 9. Per què ens refiem del mode calculat?

Vam comprovar tres coses al cas 89, el tall de la línia 55–56 que dona l’exponent més alt de la passada del 118. En doblar els passos per període, l’exponent d’uns +91,30 s⁻¹ es mou només 1,24 × 10⁻⁴ s⁻¹ i l’error de tancament es redueix gairebé quatre vegades. En comparar Arnoldi amb l’espectre complet del mateix operador, els exponents coincideixen dins d’1,48 × 10⁻¹¹ s⁻¹.

Finalment vam pertorbar les equacions EMT no lineals en la direcció del mode i mesurar el creixement al cap d’un període. El multiplicador de Floquet és aproximadament 6,20925. Amb les dues magnituds provades, l’error relatiu màxim del multiplicador observat queda per sota de 0,002%. Això comprova la coherència numèrica sobre les trajectòries que hem calculat.

## 10. Què hem observat en els 239 N−1?

El cens estàtic ja ha desat els 239 talls simples. Nou formen illes i en un no convergeix el flux. Dels 229 que convergeixen, 225 tenen alguna violació de tensió i 4 passen els límits comprovats. En 22 casos apareix una violació en un bus que passava el control al cas base. La distinció és important perquè el cas base ja té una desviació al bus 38.

En la passada modal, 228 N−1 tenen un mode creixent verificat, inclosos els quatre talls que passen els límits estàtics comprovats. El tall del generador de referència 65_1 queda obert a la inicialització EMT. Així es veu amb un exemple concret que un flux convergit dins dels límits comprovats i el diagnòstic dinàmic responen preguntes diferents.

## 11. On són els talls que s’aturen abans dels modes?

La figura representa la topologia del RAW original. Les distàncies al dibuix es trien per llegibilitat. Les nou branques blaves formen illes quan es retiren individualment. La línia discontínua vermella és la 65–68, on el flux no convergeix. El rombe indica el bus del generador 65_1. Cada marca correspon a un experiment diferent.

## 12. Què ens donarà el cens dels dobles talls?

El job del cens llegeix les 28.441 parelles del catàleg i a cadascuna aplica el tall directament. Si la xarxa es fragmenta, deixa constància de l’impacte de separar-la. Si es manté connectada, calcula el flux i compara les tensions amb el cas base. El recompte dels casos que convergeixen ens ajudarà a dimensionar la fase modal.

Quan es tanqui el cens, per a cada element podrem revisar els seus 238 companys: quants casos presenten cada problema, quants passen les comprovacions i amb quin company s’observa el pitjor impacte. Els dobles talls estan en curs en l’edició actual d’aquestes diapositives.

## 13. Què passa si simulem algunes parelles?

Els dos circuits en paral·lel 56–59 donen un mode creixent quan es desconnecten simultàniament. Ens passa el mateix amb el generador 66 i el transformador 65–66. Als cinc dobles talls veïns a la línia 65–68, la xarxa queda connectada i el flux continua sense convergir.

El cas 28008 fa visible la diferència entre els dos tipus d’evidència. Té una fallada heretada i, quan l’avaluem directament, la inicialització EMT el deixa no resolt. Vam seleccionar aquests contrastos per entendre la regla en configuracions concretes.

## 14. Com mesurem la criticitat sense pesos?

Per a un element, el N−1 és un únic cas. El resultat ha de conservar el motiu i, quan tinguem una magnitud, la seva unitat. Per exemple, podem ordenar talls que formen illes per MW de demanda nominal separada.

Al N−2 dividim els casos amb fallada observada pel total de parelles que inclouen l’element. Per al límit superior hi sumem els casos oberts. Això dona una fracció descriptiva del catàleg, amb totes les parelles comptades igual. La fracció diu amb quants companys passa el problema. El pitjor impacte diu fins on pot arribar en una parella concreta.

## 15. Com mostrarem els dos rànquings?

En N−1 ja podem mostrar una comparació directa. El tall de la línia 110–112 separa 25 MW de demanda nominal de l’illa de referència, el de la línia 12–117 en separa 21,23 i el de la 85–86 en separa 21. Aquesta demanda queda en una altra illa. Per saber quanta deixa de rebre subministrament s’hauria d’avaluar cada illa. En un criteri diferent, la línia 55–56 té el mode creixent més alt del catàleg N−1.

La proposta per al paper és recuperar les barres horitzontals de Matplotlib en dos panells. Al de N−2, les barres mostraran la fracció de parelles per diagnòstic i el company del pitjor cas segons el criteri mostrat. El CSV conservarà els 239 elements. El panell N−2 s’omplirà a partir del cens directe complet.

## 16. Què podem afirmar del model elèctric?

El cas base ja té un mode creixent d’uns +32,08 s⁻¹. A més, el despatx original implica prop de 4.533 MW d’absorció al generador de referència i una injecció reactiva d’uns 1.682 MVAr davant dels 366 MVAr de límit al fitxer. Això situa els resultats en el model calculat amb el RAW original i les seves condicions de funcionament. Quantificar com canvia un mode concret quan tallem un element requeriria emparellar el mode del cas base amb el del posttall. A la part estàtica, el cas base té una violació de tensió al bus 38 i el RAW no aporta límits tèrmics positius a les 186 branques. La tensió i l’estabilitat es poden comparar amb la seva referència dins d’aquest model.

## 17. Com organitzem el treball amb PyCOMPSs?

Cada worker rep la definició d’un cas, carrega la xarxa, aplica el tall i retorna un resultat. El mestre és l’únic que escriu a SQLite. El lot controla quants resultats es desen per transacció. Les tasques poden avançar en paral·lel mentre el mestre recull i desa els resultats. Acabem la fase N−1 abans de decidir quines parelles reben una tasca. Si el job s’interromp, la represa selecciona els casos pendents de la BD.

## 18. On es concentra el cost?

La passada de producció de 212 casos modals en un node va durar 5 h 19 min de Slurm. El mestre va dedicar-hi uns 1,6 segons a persistència. La mediana per cas va ser d’uns 121 segons per construir l’operador de Floquet i 9 segons per a Arnoldi. En el perfil detallat d’un cas, 117 dels 121 segons de construcció eren avaluacions dels jacobians.

Les etapes prèvies també varien entre talls. Al lot de producció la mediana total per cas va ser 317 s per a línies, 502 s per a generadors i 277 s per a transformadors.

## 19. Com separem l’escalabilitat de la poda?

El benchmark fa servir els mateixos 32 casos que arriben als modes en totes les execucions. Cada configuració té tres repeticions. Les sis es van executar amb assignacions de nodes disjuntes i memòries cau i bases de dades independents. Vam mantenir fixats l’entorn, les toleràncies i els recursos per node. Fem servir 16 slots de CPU per node i quatre unitats de còmput per tasca, amb un fil natiu per tasca. Això permet fins a quatre tasques simultànies per node.

## 20. Què guanyem amb dos nodes?

Amb un node la mediana de processament és de 1.759 s i amb dos baixa a 899 s. Això dona 1,96× de guany i un 97,9% d’eficiència per a aquesta càrrega. Les durades de Slurm van ser d’uns 30 i 16 minuts. El cost reservat passa d’aproximadament 0,50 a 0,52 node-hores de mediana, un augment del 5% amb les dades originals.

Els 32 diagnòstics coincideixen en les sis execucions. La diferència màxima entre exponents és de 3,00 × 10⁻¹⁰ s⁻¹. L’afirmació d’escalabilitat es refereix a passar d’un a dos nodes amb aquesta càrrega fixa.

## 21. Com comprovem el recorregut complet?

El cas IEEE 9 ens va servir per comprovar que una comanda crea el catàleg i produeix els informes. Per al 118, el cens directe llegeix el checkpoint en mode de lectura i desa un CSV de casos i un d’elements per nivell. Cada cas conserva el seu diagnòstic i els components que hem desconnectat. Això ens permet comprovar els rànquings, obrir una parella concreta i reproduir-la. El cas base dona la referència de tensió per a la mateixa xarxa.

## 22. Què tenim i què queda per comprovar?

«Ja tenim els resultats dels talls simples del 118 i sabem on es concentren els efectes més greus en algunes mètriques. També hem validat directament uns quants dobles talls i hem mesurat el guany del paral·lelisme. Ara volem completar el cens N−2, comparar impactes entre els 239 elements i afegir-hi l’estabilitat modal amb una cobertura explícita.»

## Si hi ha preguntes

- **Canviaria res si modeléssim A i després B?** Hauríem d’afegir el temps entre fallades i la trajectòria intermèdia. El pipeline estudia les configuracions amb els dos elements desconnectats.
- **Podem dir que un segon tall mai arregla el sistema?** Treure branques d’un conjunt fix de busos conserva les illes existents. Pel flux i els modes, la segona desconnexió pot canviar la solució. Per això els resultats heretats queden identificats i els contrastos directes es documenten a part.
- **Quin és el resultat principal del benchmark?** Per als mateixos 32 casos, el temps de processament es redueix gairebé a la meitat amb dos nodes, amb un increment aproximat del 5% en node-hores.
- **Què diferencia l’índex actual del gràfic antic?** La fracció actual dona el mateix pes a cada parella i presenta els talls simples i dobles en panells amb mètriques pròpies.

## Referències del projecte

- [Manuscrit IEEE](../main.pdf)
- [Protocol i mesures del benchmark](../../validation/PERFORMANCE.md)
- [Comanda de reproducció del 118](../../README.md)

- [Plantilla Beamer del CITCEA](https://github.com/alexusgracia/citcea_slides)
