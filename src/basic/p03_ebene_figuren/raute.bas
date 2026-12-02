## name: raute
## gruppe: 6
## syntax: raute(e,f)
## kurz: Raute (Rhombus) aus den Diagonalen e und f: A, a, u, ha
## param: e | Diagonale e | 8
## param: f | Diagonale f | 6
## beispiel: raute(8,6)
## hinweis: Wurzel-Ergebnisse als Dezimalzahl: Ergebnis mit ctrl+enter bzw. approx(...) berechnen
Define LibPub raute(zze,zzf)=Func
©raute(e,f): Raute aus den Diagonalen: A=e·f/2, Seite a, u=4·a, ha=A/a
Local zzs
If string(zze)="x" or string(zzf)="x" Then
Return "Fehler: e und f müssen Zahlen sein (kein x möglich; A=e·f/2 mit x: deltoid)"
EndIf
If approx(zze)<=0 or approx(zzf)<=0 Then
Return "Fehler: die Diagonalen müssen größer als 0 sein"
EndIf
zzs:=sqrt(zze^2+zzf^2)/2
Return ["Fläche A",zze*zzf/2;"Seite a",zzs;"Umfang u",4*zzs;"Höhe ha",zze*zzf/(2*zzs)]
EndFunc
