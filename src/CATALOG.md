# MATHE library – function catalog

Library document name: `mathe` (file `mathe.tns`). All names lowercase ASCII, max 15 chars.
"x-style" = the function takes ALL quantities of a formula; the caller passes the free symbol `x`
for each unknown quantity. Unknown detection in Basic: `string(arg)="x"`.
"table" = result is a label table: 2-column matrix written as `["Label",value;"Label2",value2]` (German labels; see CONVENTIONS.md §4).
Angles are in DEGREES for all geometry functions (groups 6-11) unless stated; oscillation /
rotation / polar-coordinate functions use RADIANS (as usual in physics and engineering).
Interest rates are decimals (0.03 = 3 %; the user may also type 3%).
Vectors may be given as lists {1,2,3} or as row/column matrices; results are lists.
Label-table values are never lists/matrices: vectors or solution lists inside a table are shown as strings via string(list).
Groups (= chapter numbers used by hilfe()/kapitel(n) and by the app menu):
1-24 = the usual school topics (titles in `src/meta/groups.json`); 25 Einheiten & Verhältnisse;
26 Schwingung & Rotation; 27 Funktionen in 2 Variablen; 28 Verflechtung & Population;
29 Wachstum, Zerfall, Sterilisation; 30 Ergebnis prüfen (checkers).

## P01 mengen-einheiten
| name(params) | group | semantics / output |
|---|---|---|
| istelement(e,m) | 1 | true/false: e ∈ M (m = list) |
| schnittmenge(a,b) | 1 | list A ∩ B (no duplicates, order of a) |
| vereinigung(a,b) | 1 | list A ∪ B (no duplicates) |
| differenzmenge(a,b) | 1 | list A \ B |
| teilmenge(a,b) | 1 | table: "A ⊆ B" true/false, "A ⊂ B (echt)" true/false |
| zahlenmenge(z) | 1 | string naming the smallest number set containing z: N, Z, Q, R (irrational/symbolic real), C |
| vorsilbe(w,von,nach) | 2 | number: convert value between SI prefixes given as strings "T","G","M","k","h","da","" (none; also "1"),"d","c","m","µ" (also "u"),"n","p" |
| vorsilben() | 2 | table of all prefixes: symbol, name, power of ten |
| gleitkomma(z) | 25 | table: Mantisse m (1 ≤ \|m\| < 10), Exponent p, with z = m·10^p (z=0 → m=0,p=0) |
| zahlenname(p) | 25 | table for the power of ten 10^p (p multiple of 3, 0..63): Name lange Skala (Million, Milliarde, Billion, …), Name kurze Skala (million, billion, trillion, …) |
| umrechnen(w,von,nach) | 25 | number: unit conversion by unit strings. Lengths km,m,dm,cm,mm,µm(um),nm; areas km2,ha,a,m2,dm2,cm2,mm2; volumes m3,dm3,cm3,mm3,hl,l/L,dl,cl,ml/mL,µl/µL(ul/uL),nl/nL; masses t,kg,dag,g,mg,µg(ug),ng; time d,h,min,s,ms; amount mol,mmol,µmol(umol); dimensionless "1","%","promille","ppm","ppb". Compound units "a/b" (e.g. "mg/L"→"µg/mL", "km/h"→"m/s", "mg/kg"→"ppm"). Error string if kinds differ / unknown unit |
| mmolzumg(c,mm) | 25 | number: c [mmol/L] · mm [g/mol] / 10 → mg/dL |
| mgzummol(c,mm) | 25 | number: c [mg/dL] · 10 / mm → mmol/L |
| proportion(a,b,c,d) | 25 | x-style (exactly one x): a : b = c : d → table a,b,c,d (also Strahlensatz / Ähnlichkeit) |
| teilen(g,v) | 25 | list: divide total g in the ratio list v, e.g. teilen(100,{1,4}) → {20,80} |
| massstab(pl,m,wi) | 25 | x-style (one x): scale 1:m, pl = length in plan, wi = real length (same unit): wi = pl·m → table |
| verduennung(c0,v0,v1) | 25 | table: Verdünnungsfaktor F = v1/v0, Konzentration nachher c0/F (v0 = volume taken, v1 = volume after filling up) |
| verdkette(c0,fl) | 25 | table: concentration after each step for the factor list fl, and total factor (product) |
| mischung(c1,v1,c2,v2) | 25 | table: Gesamtmenge v1+v2, Konzentration (c1·v1+c2·v2)/(v1+v2) |
| mischkreuz(c1,c2,cz) | 25 | table: parts of solution 1 and 2 (ratio v1:v2 = (c2−cz):(cz−c1)) to reach target cz; error if cz not between c1 and c2 |

## P02 algebra
| name(params) | group | semantics / output |
|---|---|---|
| gleich(a,b) | 30 | string: "RICHTIG: gleichwertig" / "FALSCH: nicht gleich" / "UNKLAR: ..." — CAS simplification of a−b, then numeric spot checks (single-letter variables a..z get fixed non-integer positive test values) |
| istlsg(gl,v,w) | 30 | string RICHTIG/FALSCH: does v=w satisfy the equation gl (a decimal w counts if a solution rounds to it; other variables are checked with sample values) |
| binomisch(a,b,n) | 3 | expanded (a+b)^n |
| nwurzel(a,n) | 3 | a^(1/n) (n-th root), exact |
| ausmultipl(t) | 3 | expand(t) |
| faktorisiere(t) | 3 | factor(t) |
| potenzcheck(t) | 3 | table: Ausmultipliziert, Faktorisiert, Gemeinsamer Nenner (expand / factor / comDenom of term t) — to compare with a hand simplification |
| loga(a,b) | 4 | log base a of b |
| lg(b) | 4 | log base 10 |
| ld(b) | 4 | log base 2 |
| quadgl(a,b,c) | 5 | table for a·x²+b·x+c=0: Diskriminante, x1, x2 (complex if D<0), Scheitel xs, Scheitel ys; a=0 → error |
| pqformel(p,q) | 5 | table for x²+p·x+q=0: Diskriminante (p/2)²−q, x1, x2 |
| vieta(x1,x2) | 5 | table: p = −(x1+x2), q = x1·x2 |
| linearfaktoren(t,v) | 5 | factorisation of polynomial t in variable v into linear factors (complex factors if needed) |
| loesegl(gl,v) | 5 | list of real solutions of equation gl for variable v (German alias of zeros/solve) |

## P03 ebene-figuren
| name(params) | group | semantics / output |
|---|---|---|
| dreieck(a,b,c,wa,wb,wc) | 8 | general triangle solver. Exactly three quantities known (at least one side), others x. Cases SSS, SWS, WSW/SWW, SSW (0, 1 or 2 solutions). Table: a,b,c,α,β,γ (degrees), Fläche A, Umfang u, Umkreisradius R, Inkreisradius, Höhen ha,hb,hc. Two solutions → 3-column table (label, Lösung 1, Lösung 2). Decimal results |
| heron(a,b,c) | 6 | area by Heron's formula (exact) |
| dreieckgh(g,h,fl) | 6 | x-style (one x): A = g·h/2 → table |
| rechtwdreieck(a,b,c) | 6 | right triangle, c hypotenuse, exactly one x → table a,b,c,α,β (deg),A,u,hc,p,q (hc²=p·q, a²=c·p, b²=c·q) |
| hoehensatz(p,q,h) | 6 | x-style (one x): h² = p·q (Höhensatz) |
| kathetensatz(a,c,p) | 6 | x-style (one x): a² = c·p (Kathetensatz) |
| istrechtwinklig(a,b,c) | 6 | string: is the triangle with sides a,b,c right-angled (which side is the hypotenuse) or not |
| gleichsdreieck(a,h,fl) | 6 | equilateral triangle, exactly one known → table a,h,A,u |
| quadrat(a,fl,u) | 6 | exactly one known → table a,A,u,Diagonale |
| rechteck(a,b,fl,u) | 6 | exactly two known → table a,b,A,u,Diagonale (A&u known → quadratic; error if impossible) |
| raute(e,f) | 6 | table: A = e·f/2, Seite a, Umfang u, Höhe ha |
| parallelogramm(a,b,ha) | 6 | table: A = a·ha, u = 2a+2b, hb = A/b |
| trapez(a,c,h,fl) | 6 | x-style (one x): A = (a+c)·h/2 → table incl. Mittellinie |
| deltoid(e,f,fl) | 6 | x-style (one x): A = e·f/2 |
| kreis(r,fl,u) | 6 | exactly one known → table r,d,A,u (exact with π) |
| kreissektor(r,al,b,fl) | 6 | exactly two known of r, α (deg), Bogen b, Fläche A → all four |

## P04 koerper-trig
| name(params) | group | semantics / output |
|---|---|---|
| prisma(g,ug,h) | 7 | table V = G·h, M = uG·h, O = 2G+M |
| zylinder(r,h,v) | 7 | exactly one x of r,h,V → table r,h,V,M,O |
| quader(a,b,c,v) | 7 | exactly one x → table a,b,c,V,O,Raumdiagonale |
| wuerfel(a,v,o) | 7 | exactly one known → table a,V,O,Raumdiagonale |
| pyramide(g,h,v) | 7 | x-style (one x): V = G·h/3 |
| quadpyramide(a,h) | 7 | square pyramid: table V, Seitenhöhe, Mantel M, Oberfläche O, Seitenkante |
| kegel(r,h,v) | 7 | exactly one x of r,h,V → table r,h,s,V,M,O |
| kugel(r,v,o) | 7 | exactly one known → table r,d,V,O |
| gradzurad(w) | 8 | w·π/180 (exact) |
| radzugrad(w) | 8 | w·180/π |
| winkelumr(w,von,nach) | 8 | angle conversion between "grad", "rad", "gon" (exact) |
| sinwinkel(s) | 8 | list of the two angles in [0°,180°] whose sine is s (script 1.2.1: Sinussatz ambiguity) |
| sinusfkt(am,om,ph) | 8 | textbook form y = A·sin(ω·t+φ): table A, ω, φ, T = 2π/ω, f = 1/T, t0 = −φ/ω |
| schwingung(am,om,p0) | 26 | script form y = A·sin(ω·(x+φ0)): table A, ω, φ0, T, f, Verschiebung −φ0, φ = ω·φ0 |
| kreisfrequenz(om,t,f) | 26 | exactly one known of ω, T, f → all three (ω = 2πf, T = 1/f) |
| sincos(c1,c2,om) | 26 | C1·sin(ωx)+C2·cos(ωx) → table A = √(C1²+C2²), ω·φ0 (rad, atan2(C2,C1)), φ0 |
| sincosrueck(am,om,p0) | 26 | table C1 = A·cos(ω·φ0), C2 = A·sin(ω·φ0) |
| rotation(r,om) | 26 | table v = r·ω, a = r·ω² (ω in 1/s) |
| upmzuomega(n) | 26 | ω = n·π/30 (n in U/min) |
| omegazuupm(om) | 26 | n = ω·30/π |
| rzb(r,om,z) | 26 | x-style (one x): RZB = ω²·r/g with g = 9.81 |
| zentrifuge(dr,d,eta,r,om) | 26 | table: Absetzgeschwindigkeit v = Δρ·d²/(18·η)·r·ω², Zentrifugalbeschl. a, RZB, Sinkgeschw. im Schwerefeld (g=9.81) |
| polarzukart(r,ph) | 26 | table x = r·cos φ, y = r·sin φ (φ in rad) |
| kartzupolar(xk,yk) | 26 | table r, φ (rad, in (−π, π]), φ (degrees) |
| schiefeebene(m,st) | 26 | m in kg, st = slope in percent → table Steigungswinkel (deg), Gewichtskraft m·9.81, Hangabtriebskraft, Normalkraft |

## P05 komplex-vektoren
| name(params) | group | semantics / output |
|---|---|---|
| kpolar(z) | 9 | table: Realteil a, Imaginärteil b, Betrag r, Argument φ (deg), Argument φ (rad) |
| kausgrad(r,ph) | 9 | complex number r·(cos φ + i·sin φ), φ in degrees |
| kausrad(r,ph) | 9 | same, φ in radians |
| kpotenz(z,n) | 9 | z^n (table: Ergebnis, Betrag, Argument deg) |
| kwurzeln(z,n) | 9 | list of all n complex n-th roots of z |
| vektorpq(p,q) | 10 | list q − p |
| vbetrag(a) | 10 | \|a\| |
| skalarprodukt(a,b) | 10 | a·b |
| vwinkel(a,b) | 10 | angle between a and b in degrees |
| normalvektor(a) | 10 | 2D: {−a2, a1} |
| einheitsvektor(a) | 10 | a/\|a\| |
| kreuzprodukt(a,b) | 10 | 3D cross product (list) |
| istorthogonal(a,b) | 10 | true/false |
| istparallel(a,b) | 10 | true/false |
| vektoren(a,b) | 10 | table: \|a\|, \|b\|, a·b, Winkel (deg), orthogonal?, parallel?, and for 3D: a×b, Fläche Parallelogramm |
| abstand(p,q) | 10 | distance between two points |
| mittelpunkt(p,q) | 10 | midpoint (list) |

## P06a geraden
| name(params) | group | semantics / output |
|---|---|---|
| gerade2p(p,q) | 11 | 2D points as lists: table Steigung k, Abschnitt d, Steigungswinkel α (deg), Richtungsvektor, Normalvektor, allgemeine Form a,b,c (a·x+b·y=c), Nullstelle; vertical line handled (k undefined) ; 3D points: table Richtungsvektor only + Parameterform |
| geradekd(k,d) | 11 | from y = k·x+d: same table |
| geradeabc(a,b,c) | 11 | from a·x+b·y=c: same table |
| geradepr(p,g) | 11 | from point and direction vector (2D): same table |
| geradepn(p,n) | 11 | from point and normal vector (2D): same table |
| schnittpunkt(k1,d1,k2,d2) | 11 | table: Schnittpunkt x,y and Schnittwinkel (deg) or message parallel/identisch |
| schnittpar(p1,g1,p2,g2) | 11 | parametric lines X = P+t·g in 2D/3D: table Schnittpunkt, t, s — or string "parallel", "identisch", "windschief" |
| punktaufgerade(p,p0,g) | 11 | true/false (point p on line P0 + t·g) |
| steigungswinkel(k) | 11 | arctan(k) in degrees |
| steigung(al) | 11 | tan(α), α in degrees |
| abstandpunktg(p,p0,g) | 11 | distance of point p from line P0 + t·g (2D or 3D) |

## P06b matrizen
| name(params) | group | semantics / output |
|---|---|---|
| mattyp(a) | 12 | string "m × n" (rows × columns) |
| matprodukt(a,b) | 12 | A·B, or error string explaining why the product does not exist (types) |
| inverse(a) | 12 | A^-1 or error string (not square / det = 0) |
| transponiert(a) | 12 | transpose |
| determinante(a) | 12 | det |
| einheitsmatrix(n) | 12 | identity |
| lgs(a,b) | 12 | solve A·x = b: unique solution as list; otherwise a string (keine / unendlich viele Lösungen) — use rref(augment(a,b)) for details |
| lgsprobe(a,b,xv) | 30 | string RICHTIG/FALSCH: does xv solve A·x = b |
| produktion(a,n) | 12 | x = (E−A)^-1·n (list) |
| nachfrage(a,xv) | 12 | n = (E−A)·x (list) |
| abbildung(m,v) | 28 | M·v (linear map), result list |
| abbmatrix(fl,vl) | 28 | Funktionsmatrix of a linear map: fl = list of component expressions, vl = list of variables, e.g. abbmatrix({2*x+y,-2*x+3*y,-x},{x,y}) |
| bedarf(m,p) | 28 | requirement vector M·p (list) |
| gesamtbedarf(mrz,mzp) | 28 | matrix M_RZ·M_ZP |
| rohstoffe(mrz,mzp,p) | 28 | M_RZ·M_ZP·p (list) |
| leslie(f,b) | 28 | Leslie matrix from fertility list f (n) and transition list b (n−1) |
| population(l,p0,k) | 28 | L^k·p0 (list) |
| populationen(l,p0,k) | 28 | numeric matrix: row j = period j−1 (0..k), first column = period number, then the class sizes, last column = total |

## P07a folgen-aenderung
| name(params) | group | semantics / output |
|---|---|---|
| arifolge(a1,d,n,an) | 13 | x-style (one x): a_n = a1+(n−1)·d → table a1,d,n,an,sn |
| arireihe(a1,d,n,sn) | 13 | x-style (one x): s_n = n/2·(2·a1+(n−1)·d) → table (positive n) |
| geofolge(b1,q,n,bn) | 13 | x-style (one x): b_n = b1·q^(n−1) → table b1,q,n,bn,sn |
| arifolge2(n1,a1,n2,a2) | 13 | arithmetic sequence from two terms a_n1, a_n2: table a1, d, explizites Gesetz |
| geofolge2(n1,b1,n2,b2) | 13 | geometric sequence from two terms: table b1, q (positive root), explizites Gesetz |
| georeihe(b1,q,n,sn) | 13 | x-style (one x; q numerically): s_n = b1·(q^n−1)/(q−1) |
| georeiheunendl(b1,q,s) | 13 | x-style (one x): s = b1/(1−q), requires \|q\|<1 else string "divergent" |
| folgentyp(l) | 13 | table: Typ (arithmetisch/geometrisch/weder), d or q, explizites Gesetz in n, nächstes Glied |
| folgenglieder(t,v,n1,n2) | 13 | list of terms of explicit law t(v) for v = n1..n2 |
| folgerekursiv(a1,t,v,n) | 13 | list of first n terms of a_(k+1) = t(a_k), t expression in v |
| geosumme(q,n) | 13 | script form: sum_{k=0}^{n} q^k = (q^(n+1)−1)/(q−1) |
| summe(t,v,a,b) | 13 | sum of t for v = a..b |
| aenderung(f,v,a,b) | 14 | table: f(a), f(b), absolute Änderung, relative Änderung, in Prozent, Differenzenquotient |
| aenderungwerte(ya,yb) | 14 | table: absolut, relativ, Prozent, Faktor |
| diffquotient(f,v,a,b) | 14 | (f(b)−f(a))/(b−a) |
| mittlaenderung(xl,yl) | 14 | list of mean rates of change between consecutive data points |

## P07b wachstum
| name(params) | group | semantics / output |
|---|---|---|
| linwachstum(n0,k,t,nt) | 15 | x-style (one x): N = N0 + k·t |
| expwachstum(n0,la,t,nt) | 15 | x-style (one x): N = N0·e^(λ·t) (λ<0 = Abnahme) |
| expwachstuma(n0,a,t,nt) | 15 | x-style (one x): N = N0·a^t |
| beschrwachstum(s,n0,la,t,nt) | 15 | x-style (one x): N = S − (S−N0)·e^(−λ·t) |
| logwachstum(s,n0,la,t,nt) | 15 | x-style (one x): N = S/(1+c·e^(−λ·t)), c = (S−N0)/N0; table also shows c and the Wendezeit ln(c)/λ (where N = S/2) |
| logistischk(al,om,k,t,xt) | 29 | x-style (one x): script form X = α·ω/(α+(ω−α)·e^(−ω·k·t)) |
| expform(q) | 29 | table for factor q per time unit: Prozent p = (q−1)·100, μ = ln q, λ2 = log2 q, ζ = lg q, Verdopplungszeit (q>1) or Halbwertszeit (q<1) |
| expfunktion2p(x1,y1,x2,y2) | 29 | y = a·q^x through two points: table a, q, μ = ln q, Verdopplungs-/Halbwertszeit |
| potenzfkt2p(x1,y1,x2,y2) | 29 | y = a·x^b through two points: table a, b |
| kenngroessen(art,w) | 29 | art ∈ "mu","hwz","vd","tau","d","q": table μ, q = e^(±μ)…, Halbwerts-/Verdopplungszeit ln2/μ, mittlere Lebensdauer 1/μ, Dezimalreduktionszeit ln10/μ |
| muausfaktor(fk,t) | 29 | growth by the factor fk within time t: table μ = ln(fk)/t, Verdopplungs-/Halbwertszeit, Faktor pro Zeiteinheit |
| verdopplung(mu) | 29 | ln(2)/μ |
| halbwertszeit(mu) | 29 | ln(2)/μ |
| dezimalredukt(mu) | 29 | ln(10)/μ |
| lebensdauer(mu) | 29 | 1/μ |
| sterilisation(n0,nt,t) | 29 | from N0, N(t), t: table μ, Halbwertszeit, mittlere Lebensdauer, D-Wert, Zehnerpotenz-Reduktion lg(N0/Nt) |
| logmittel(a,b) | 29 | geometric mean √(a·b) = midpoint on a log scale |
| dekaden(a,b) | 29 | lg(b/a) |

## P08 analysis-1
| name(params) | group | semantics / output |
|---|---|---|
| ableitung(f,v) | 16 | f' |
| ableitung2(f,v) | 16 | f'' |
| ableitungn(f,v,n) | 16 | n-th derivative |
| ableitungan(f,v,x0) | 14 | f'(x0) (Differenzialquotient) |
| istableitung(f,v,mein) | 30 | string RICHTIG / FALSCH (+ correct derivative) |
| stammfunktion(f,v) | 16 | antiderivative (without +C) |
| iststammfkt(f,v,mein) | 30 | string RICHTIG/FALSCH: is d(mein)/dv ≡ f |
| bestintegral(f,v,a,b) | 16 | definite integral |
| flaeche(f,v,a,b) | 16 | area between graph and axis = ∫\|f\| |
| flaechezwischen(f,g,v,a,b) | 16 | ∫\|f−g\| |
| mittelwertfkt(f,v,a,b) | 16 | linear mean 1/(b−a)·∫f |
| rotvolumenx(f,v,a,b) | 16 | π·∫f² dv |
| rotvolumeny(g,v,c,d) | 16 | π·∫g² dv with g = x as a function of y (v = y) |
| bogenlaenge(f,v,a,b) | 16 | ∫√(1+f'²) |
| tangente(f,v,x0) | 16 | table: Punkt x0, y0, Steigung k, Tangente (expression k·v+d) |
| normale(f,v,x0) | 16 | table for the normal line |
| nullstellen(f,v) | 16 | list of real zeros |
| extremstellen(f,v) | 16 | numeric matrix, one row per stationary point: x, y, Art (1 = Hochpunkt, −1 = Tiefpunkt, 0 = Sattel-/Terrassenpunkt) (spalten metadata), or string if none |
| wendestellen(f,v) | 16 | numeric matrix rows x, y of the inflection points (f''=0 with f'''≠0), or string if none |
| kurvendisk(f,v) | 16 | label table: f', f'', Nullstellen (list), y-Achsenabschnitt, Extremstellen (list of x), Wendestellen (list of x) — details via extremstellen/wendestellen |
| wertetabelle(f,v,a,b,s) | 27 | matrix [x, f(x)] from a to b step s |
| mittelwertsatz(f,v,a,b) | 14 | list of ξ in (a,b) with f'(ξ) = (f(b)−f(a))/(b−a) |
| grenzwert(f,v,a) | 14 | limit of f for v → a (a may be ∞) |

## P09 analysis-2
| name(params) | group | semantics / output |
|---|---|---|
| wertetabelle2(g,v1,v2,l1,l2) | 27 | function table: first row/column headers = values of l1 (x) and l2 (y), cells g(x,y) |
| partiell(g,v1,v2) | 27 | table: partial derivative w.r.t. v1, w.r.t. v2 |
| gradient(g,v1,v2) | 27 | list {g_v1, g_v2} |
| gradientan(g,v1,v2,x0,y0) | 27 | gradient at a point (list) |
| tangentialebene(g,v1,v2,x0,y0) | 27 | table: z0, g_x(x0,y0), g_y(x0,y0), Ebene z = … (expression) |
| hesse(g,v1,v2) | 27 | 2×2 matrix of second partial derivatives |
| extrema2(g,v1,v2) | 27 | numeric matrix, one row per critical point: x, y, z, D = gxx·gyy−gxy², Art (1 = Maximum, −1 = Minimum, 0 = Sattelpunkt, 2 = keine Entscheidung) (spalten metadata), or string if none |
| hoehenlinie(g,v1,v2,c) | 27 | contour g = c solved for v2 (list of expressions in v1) |
| dgltypa(f,v,x0,y0) | 17 | y' = f(v), y(x0) = y0 → y(v) expression |
| dgltypb(mu,k,v,x0,y0) | 17 | y' = μ·(y+K), y(x0)=y0 → table: C, Lösung y = C·e^(μ·v) − K |
| dgllinear(a,s,v,x0,y0) | 17 | y' + a·y = s(v), y(x0)=y0 → table: yh (form), yp, C, Lösung y |
| dgltrennbar(f,g,v,w,x0,y0) | 17 | y' = f(v)·g(w), w = symbol for y, y(x0)=y0 → table: implizite Lösung, Lösung y (if solvable) |
| istdgllsg(r,v,w,kand) | 30 | string RICHTIG/FALSCH: does y = kand(v) satisfy y' = r(v,w) (w = symbol for y) |

## P10 statistik
| name(params) | group | semantics / output |
|---|---|---|
| statistik(l) | 18 | table: n, arithm. Mittel, geom. Mittel (only if all >0), Median, q1, q3 (school definition), Minimum, Maximum, Spannweite, Quartilsabstand, Varianz s², Standardabw. s, Varianz s²(n−1), Standardabw. s(n−1) |
| statistikh(w,h) | 18 | same for values w with absolute frequencies h |
| relhaeufigkeit(h) | 18 | list h_i = H_i/n |
| geomittel(l) | 18 | geometric mean |
| quartile(l) | 18 | table: q1, q2 (Median), q3 by the school definition (at least 25 % of the values ≤ q1 and at least 75 % ≥ q1, analogously for q3), and q1/q3 by the "median of halves" method (built-in of the device) |
| boxplot(l) | 18 | table: Minimum, q1, Median, q3, Maximum |
| linregression(xl,yl) | 20 | table: k, d, r, r², n, X = Σx, Y = Σy, Q = Σx², Z = Σxy |
| regrprognose(xl,yl,x0) | 20 | k·x0+d |
| korrelation(xl,yl) | 20 | Pearson r |
| fehlerquadrate(xl,yl,k,d) | 20 | Σ(k·x_j+d−y_j)² |
| expregression(xl,yl) | 29 | fit y = a·e^(μ·x) by linear regression of ln y: table a, μ, q = e^μ, r |
| potregression(xl,yl) | 29 | fit y = a·x^b by linear regression of lg y on lg x: table a, b, r |

## P11 wahrscheinlichkeit
| name(params) | group | semantics / output |
|---|---|---|
| fakultaet(n) | 19 | n! |
| binomialkoeff(n,k) | 19 | n over k |
| laplace(g,m) | 19 | g/m (günstige / mögliche) |
| additionssatz(pa,pb,pab,pvb) | 19 | x-style (one x): P(A∪B) = P(A)+P(B)−P(A∩B) |
| multiplsatz(pa,pba,pab) | 19 | x-style (one x): P(A∩B) = P(A)·P(B\|A) |
| bedingtew(pab,pb) | 19 | P(A\|B) = P(A∩B)/P(B) |
| bayes(pa,pba,pbna) | 19 | table: P(B) (totale W.), P(A\|B), P(¬A\|B), P(A∩B) |
| vierfeldertafel(pa,pb,pab) | 19 | label table with 3 columns: rows B, ¬B, Summe × columns A, ¬A (and row sums as further rows), then P(A\|B), P(B\|A), unabhängig (true/false) |
| erwartungswert(w,p) | 19 | table: Summe p (must be 1), μ, σ², σ |
| binomialvert(n,p,k) | 19 | table: P(X=k), P(X≤k), P(X<k), P(X≥k), P(X>k), μ, σ², σ |
| binomialbereich(n,p,k1,k2) | 19 | P(k1 ≤ X ≤ k2) |
| binomialminn(p,pw) | 19 | smallest n with P(X ≥ 1) = 1−(1−p)^n ≥ pw |
| normalvert(mu,sig,a,b) | 19 | P(a ≤ X ≤ b) |
| normalbis(mu,sig,b) | 19 | P(X ≤ b) |
| normalab(mu,sig,a) | 19 | P(X ≥ a) |
| normalinfo(mu,sig,xw) | 19 | table: z, P(X ≤ x), P(X ≥ x), Dichte f(x) |
| normalquantil(mu,sig,p) | 19 | x with P(X ≤ x) = p |
| normalsymm(mu,sig,p) | 19 | table: z, untere Grenze, obere Grenze of the symmetric interval with probability p |
| normalgl(mu,sig,xw,p) | 19 | x-style (one x): P(X ≤ xw) = p solved for μ, σ, xw or p |
| phi(z) | 19 | Φ(z) |
| phiinvers(p) | 19 | z with Φ(z) = p |
| zwert(xw,mu,sig) | 19 | (x−μ)/σ |
| sigmaumgebung(mu,sig) | 19 | table: 1σ, 2σ, 3σ intervals and their probabilities |
| streubereich(mu,sig,ga) | 19 | two-sided γ random-variation interval for a single value: table z, untere, obere Grenze (γ = 1−α; a value < 0.5 is taken as α) |
| streubereichmw(mu,sig,n,ga) | 19 | same for the sample mean (σ/√n) |
| konfintervall(xq,sig,n,ga) | 19 | confidence interval, σ known: table z, untere, obere Grenze, halbe Breite |
| konfintervallt(xq,s,n,ga) | 19 | σ unknown (t, f = n−1): table t, untere, obere Grenze, halbe Breite |
| konfintliste(l,ga) | 19 | from a data list: x̄, s(n−1), n, t, Grenzen |
| stichprobenumf(sig,br,ga) | 19 | required sample size n ≥ (z·σ/br)² for half-width br (σ known), rounded up |
| tquantil(p,f) | 19 | p-quantile of the t distribution with f degrees of freedom |

## P12 finanz
| name(params) | group | semantics / output |
|---|---|---|
| einfachzins(k0,i,n,kn) | 21 | x-style (one x): Kn = K0·(1+i·n) |
| zinseszins(k0,i,n,kn) | 21 | x-style (one x): Kn = K0·(1+i)^n; if n is the unknown also rows "n aufgerundet", "Kn nach n aufgerundet" |
| unterjaehrig(k0,im,m,n,kn) | 21 | x-style (one x of k0, im, n, kn; m known): Kn = K0·(1+im)^(n·m) |
| zinsumrechnung(i,m,im) | 21 | exactly one x of i, im (m known): im = (1+i)^(1/m)−1, i = (1+im)^m−1 |
| nominalzins(inom,m) | 21 | bank convention: table relativer Periodenzins inom/m, effektiver Jahreszins (1+inom/m)^m−1 |
| kest(i,st) | 21 | (1−st)·i, e.g. st = 0.25 |
| mittlererzins(l) | 21 | (Π(1+p_k))^(1/n) − 1 for the list of yearly rates |
| barwert(k,i,n) | 21 | K·(1+i)^(−n) |
| endwert(k,i,n) | 21 | K·(1+i)^n |
| barwertsumme(z,t,i) | 21 | sum of the present values of the payments z (list) at years t (list); see also barwerttabelle |
| barwerttabelle(z,t,i) | 21 | numeric matrix, one row per payment: Jahr, Zahlung, Barwert (spalten metadata) |
| rente(r,i,n) | 21 | table: Endwert nachschüssig, Barwert nachschüssig, Endwert vorschüssig, Barwert vorschüssig |
| rentenendwert(r,i,n,e,vs) | 21 | x-style (one x of r,i,n,e); vs = 0 nachschüssig / 1 vorschüssig; if n unknown add rounded-up n |
| rentenbarwert(r,i,n,b,vs) | 21 | x-style (one x of r,i,n,b); vs as above |
| ewigerente(r,i,b,vs) | 21 | x-style (one x of r,i,b): B = R/i (vs=0) or R·(1+i)/i (vs=1) |
| kredit(k0,i,n) | 21 | annuity loan: table Annuität, Gesamtzahlung, Zinsen gesamt |
| tilgungsplan(k0,i,n) | 21 | annuity schedule: numeric matrix, rows for years 1..n, columns Jahr, Zinsen, Tilgung, Annuität, Restschuld (spalten metadata; unrounded) |
| tilgplanraten(k0,i,n) | 21 | constant-repayment schedule (same columns) |
| tilgplanannu(k0,i,a) | 21 | schedule for a given annuity a until the debt is repaid (last payment smaller); error if a ≤ K0·i |
| kapitalwert(a0,r,i) | 22 | C0 = −A0 + Σ R_t/(1+i)^t (r = list of Rückflüsse R1..Rn) |
| internerzins(a0,r) | 22 | i_intern (decimal) with C0 = 0 |
| modinternzins(a0,r,iw) | 22 | table: Endwert E der wiederveranlagten Rückflüsse, i_mod |
| rueckfluesse(e,a) | 22 | list E_t − A_t |

## P13 wirtschaft-technik
| name(params) | group | semantics / output |
|---|---|---|
| kostenanalyse(k,v) | 23 | K expression in v: table Fixkosten, variable Kosten Kv, Grenzkosten K', Stückkosten, variable Stückkosten, Betriebsoptimum, langfr. Preisuntergrenze, Betriebsminimum, kurzfr. Preisuntergrenze, Kostenkehre |
| betriebsoptimum(k,v) | 23 | table: x_opt (minimum of average cost, x>0), langfristige Preisuntergrenze |
| betriebsminimum(k,v) | 23 | table: x_min (minimum of average variable cost), kurzfristige Preisuntergrenze |
| kostenkehre(k,v) | 23 | list of x > 0 where K''(x) changes sign |
| stueckkosten(k,v) | 23 | K/v |
| grenzkosten(k,v) | 23 | K' |
| erloes(p,v) | 23 | table: E = p·v, Grenzerlös E' (p price: number or expression pN(v)) |
| gewinn(k,p,v) | 23 | G = p·v − K (expression) |
| gewinnanalyse(k,p,v) | 23 | table: G(x), untere Gewinngrenze, obere Gewinngrenze, gewinnmaximale Menge, maximaler Gewinn, Cournot-Punkt (x_C, p_C), Grenzgewinn G' |
| marktgleichgew(pa,pn,v) | 23 | table: Gleichgewichtsmenge, Gleichgewichtspreis |
| hoechstpreis(pn,v) | 23 | pN(0) |
| saettigung(pn,v) | 23 | list of x>0 with pN(x)=0 |
| dichte(rho,m,vo) | 24 | x-style (one x): ρ = m/V |
| kraft(f,m,a) | 24 | x-style (one x): F = m·a |
| arbeit(w,f,s) | 24 | x-style (one x): W = F·s |
| leistung(p,w,t) | 24 | x-style (one x): P = W/t |
| geschwindigkeit(v,s,t) | 24 | x-style (one x): v = s/t |
| beschleunigt(v,a,t,v0) | 24 | x-style (one x): v = a·t + v0 |
| bewegung(s,t) | 24 | s(t) expression in t: table v(t) = s', a(t) = s'' |
| bewegungausv(v,t,s0) | 24 | table: s(t) = ∫v dt with s(0)=s0, a(t) = v' |
| bewegungausa(a,t,v0,s0) | 24 | table: v(t) with v(0)=v0, s(t) with s(0)=s0 |

## Generated (build tool, from metadata): hilfe(), kapitel(n), suche(text), ueber(), selbsttest()
