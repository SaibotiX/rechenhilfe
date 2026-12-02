## name: gleichsdreieck
## gruppe: 6
## syntax: gleichsdreieck(a,h,A)
## kurz: Gleichseitiges Dreieck: eine Größe angeben, die anderen als x
## param: a | Seite a | 6
## param: h | Höhe h | x
## param: A | Flächeninhalt | x
## beispiel: gleichsdreieck(6,x,x)
## hinweis: Wurzel-Ergebnisse als Dezimalzahl: Ergebnis mit ctrl+enter bzw. approx(...) berechnen
Define LibPub gleichsdreieck(zza,zzh,zzfl)=Func
©gleichsdreieck(a,h,A): gleichseitiges Dreieck – eine Größe angeben, Rest x
Local zzk,zzv,zzs
zzk:=0
If string(zza)="x" Then
zzk:=zzk+1
EndIf
If string(zzh)="x" Then
zzk:=zzk+1
EndIf
If string(zzfl)="x" Then
zzk:=zzk+1
EndIf
If zzk/=2 Then
Return "Fehler: genau eine Größe angeben, die anderen zwei als x (x darf keinen Wert haben)"
EndIf
If string(zza)/="x" Then
zzv:=zza
ElseIf string(zzh)/="x" Then
zzv:=zzh
Else
zzv:=zzfl
EndIf
If approx(zzv)<=0 Then
Return "Fehler: die gegebene Größe muss größer als 0 sein"
EndIf
If string(zza)/="x" Then
zzs:=zza
ElseIf string(zzh)/="x" Then
zzs:=2*zzh/sqrt(3)
Else
zzs:=2*sqrt(zzfl/sqrt(3))
EndIf
Return ["Seite a",zzs;"Höhe h",zzs*sqrt(3)/2;"Fläche A",zzs^2*sqrt(3)/4;"Umfang u",3*zzs]
EndFunc
