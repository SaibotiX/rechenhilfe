## name: mittlererzins
## gruppe: 21
## syntax: mittlererzins(liste)
## kurz: Gleichwertiger konstanter Zinssatz zu wechselnden Jahreszinssätzen
## param: liste | Zinssätze der einzelnen Jahre als Liste (3 % = 0.03) | {0.03,0.03,0.0325,0.035,0.06}
## beispiel: mittlererzins({0.03,0.03,0.0325,0.035,0.06})
## hinweis: q=1+p ist das geometrische Mittel der Faktoren 1+pk (nicht das arithmetische Mittel der Zinssätze)
Define LibPub mittlererzins(zzl)=Func
©mittlererzins(liste): konstanter Zinssatz ((1+p1)·…·(1+pn))^(1/n)−1
Local zzmo,zzn,zzj,zzp
zzmo:=setMode(5,2)
If getType(zzl)="NUM" Then
Return "Fehler: die Zinssätze als Liste eingeben, z. B. {0.03,0.035,0.06}"
EndIf
zzn:=dim(zzl)
zzp:=1
For zzj,1,zzn
If zzl[zzj]<=0-1 Then
Return "Fehler: jeder Zinssatz muss größer als −1 sein (als Dezimalzahl, 3 % = 0.03)"
EndIf
zzp:=zzp*(1+zzl[zzj])
EndFor
Return zzp^(1/zzn)-1
EndFunc
