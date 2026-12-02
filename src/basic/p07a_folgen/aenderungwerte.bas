## name: aenderungwerte
## gruppe: 14
## syntax: aenderungwerte(ya,yb)
## kurz: Änderung vom Anfangswert ya zum Endwert yb: absolut, relativ, %
## param: ya | Anfangswert (vorher) | 10
## param: yb | Endwert (nachher) | 16.16
## beispiel: aenderungwerte(10,16.16)
## hinweis: absolut = yb-ya, relativ = (yb-ya)/ya, in % = relativ·100, Faktor = yb/ya (Faktor = 1 + relativ)
Define LibPub aenderungwerte(zzya,zzyb)=Func
©aenderungwerte(ya,yb): absolute/relative Änderung, Prozent, Faktor
Local zzab,zzre,zzpr,zzfk,zzt
zzab:=zzyb-zzya
zzre:="nicht definiert (ya = 0)"
zzpr:=zzre
zzfk:=zzre
zzt:=approx(zzya)
If getType(zzt)="NUM" Then
If zzt/=0 Then
zzre:=zzab/zzya
zzpr:=100*zzre
zzfk:=zzyb/zzya
EndIf
Else
zzre:=zzab/zzya
zzpr:=100*zzre
zzfk:=zzyb/zzya
EndIf
Return ["abs. Änderung",zzab;"rel. Änderung",zzre;"rel. Änd. in %",zzpr;"Faktor yb/ya",zzfk]
EndFunc
