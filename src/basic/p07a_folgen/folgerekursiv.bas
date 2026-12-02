## name: folgerekursiv
## gruppe: 13
## syntax: folgerekursiv(a1,t,v,n)
## kurz: Rekursive Folge a(k+1) = t(a(k)): Liste der ersten n Glieder
## param: a1 | erstes Glied a1 | 1
## param: t | Term für das nächste Glied, in v = vorheriges Glied, z. B. 2*v | 2*v
## param: v | Symbol für das vorherige Glied (ohne gespeicherten Wert) | v
## param: n | Anzahl der Glieder (natürliche Zahl ab 1) | 8
## beispiel: folgerekursiv(1,2*v,v,8)
## hinweis: Arithmetisch: t = v+d, geometrisch: t = v*q. Bei nichtlinearem t Dezimalzahlen eingeben (z. B. 0.5 statt 1/2), sonst werden die Brüche riesig
Define LibPub folgerekursiv(zza1,zzt,zzv,zzn)=Func
©folgerekursiv(a1,t,v,n): Liste a1, a2=t(a1), a3=t(a2), … (n Glieder)
Local zzmo,zzh,zzl,zzk
zzmo:=setMode(2,1)
zzh:=approx(zzn)
If getType(zzh)/="NUM" Then
Return "Fehler: n muss eine natürliche Zahl ≥ 1 sein (Anzahl der Glieder)"
EndIf
If zzh<1 or fPart(zzh)/=0 Then
Return "Fehler: n muss eine natürliche Zahl ≥ 1 sein (Anzahl der Glieder)"
EndIf
zzh:=exact(zzh)
zzl:=newList(zzh)
zzl[1]:=zza1
For zzk,2,zzh
zzl[zzk]:=limit(zzt,zzv,zzl[zzk-1])
EndFor
Return zzl
EndFunc
