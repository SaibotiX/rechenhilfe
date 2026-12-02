## name: sterilisation
## gruppe: 29
## syntax: sterilisation(N0,Nt,t)
## kurz: Keimzahl sinkt von N0 auf N(t) in der Zeit t: μ, HWZ, D, Dekaden
## param: N0 | Keimzahl (oder Anteil) am Anfang | 3*10^5
## param: Nt | noch LEBENDE Keime zur Zeit t (kleiner als N0) | 1.8*10^5
## param: t | Dauer | 20
## beispiel: sterilisation(3*10^5,1.8*10^5,20)
## hinweis: N(t) sind die überlebenden Keime: bei 1.2·10^5 toten von 3·10^5 ist N(t)=1.8·10^5
Define LibPub sterilisation(zzn0,zznt,zzt)=Func
©sterilisation(N0,Nt,t): Abtötung von N0 auf N(t) – μ, HWZ, Lebensdauer, D
Local zzmo,zzm
zzmo:=setMode(5,2)
If zzn0<=0 or zznt<=0 Then
Return "Fehler: N0 und N(t) müssen größer als 0 sein"
EndIf
If zzt<=0 Then
Return "Fehler: die Zeit t muss größer als 0 sein"
EndIf
If zznt>=zzn0 Then
Return "Fehler: N(t) muss kleiner als N0 sein (Abnahme)"
EndIf
zzm:=ln(zzn0/zznt)/zzt
Return ["μ in e^(-μ·t)",zzm;"Halbwertszeit",ln(2)/zzm;"Lebensdauer 1/μ",1/zzm;"D-Wert ln(10)/μ",ln(10)/zzm;"Zehnerpotenzen",log(zzn0/zznt,10);"Restanteil",zznt/zzn0;"abgetötet in %",(1-zznt/zzn0)*100]
EndFunc
