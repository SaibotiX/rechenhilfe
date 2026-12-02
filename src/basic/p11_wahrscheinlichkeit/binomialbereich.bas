## name: binomialbereich
## gruppe: 19
## syntax: binomialbereich(n,p,k1,k2)
## kurz: Binomialverteilung: P(k1 ≤ X ≤ k2) (Grenzen eingeschlossen)
## param: n | Anzahl der Versuche (natürliche Zahl ≥ 1) | 10
## param: p | Erfolgswahrscheinlichkeit pro Versuch (0 bis 1) | 0.3
## param: k1 | untere Grenze (wird mitgezählt) | 2
## param: k2 | obere Grenze (wird mitgezählt), k1 ≤ k2 ≤ n | 5
## beispiel: binomialbereich(10,0.3,2,5)
## hinweis: „mindestens 3“ = binomialbereich(n,p,3,n); „höchstens 3“ = binomialbereich(n,p,0,3); „mehr als 3“ = ab k1 = 4
Define LibPub binomialbereich(zzn,zzp,zzk1,zzk2)=Func
©binomialbereich(n,p,k1,k2): Binomialverteilung P(k1 ≤ X ≤ k2)
Local zzmo,zzm
zzmo:=setMode(5,2)
If zzn<1 or fPart(zzn)/=0 Then
Return "Fehler: n (Anzahl der Versuche) muss eine natürliche Zahl ≥ 1 sein"
EndIf
If zzp<0 or zzp>1 Then
Return "Fehler: p muss zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
If zzk1<0 or fPart(zzk1)/=0 or zzk2<0 or fPart(zzk2)/=0 Then
Return "Fehler: k1 und k2 müssen natürliche Zahlen sein (0, 1, 2, …)"
EndIf
If zzk2>zzn Then
Return "Fehler: k2 darf nicht größer als n sein"
EndIf
If zzk1>zzk2 Then
Return "Fehler: k1 darf nicht größer als k2 sein (zuerst untere, dann obere Grenze)"
EndIf
If zzp=0 or zzp=1 Then
zzm:=zzn*zzp
If zzm>=zzk1 and zzm<=zzk2 Then
Return 1
EndIf
Return 0
EndIf
Return binomCdf(zzn,zzp,zzk1,zzk2)
EndFunc
