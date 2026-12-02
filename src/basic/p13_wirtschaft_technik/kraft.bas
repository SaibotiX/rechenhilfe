## name: kraft
## gruppe: 24
## syntax: kraft(F,m,a)
## kurz: Kraft F=m·a – gesuchte Größe als x eingeben
## param: F | Kraft (in N = kg·m/s²) | x
## param: m | Masse (in kg, größer als 0) | 1200
## param: a | Beschleunigung (in m/s², negativ = Bremsen) | 2.5
## beispiel: kraft(x,1200,2.5)
## hinweis: SI-Einheiten: m in kg und a in m/s² ergeben F in N (Newton).
Define LibPub kraft(zzf,zzm,zza)=Func
©kraft(F,m,a): Kraft F=m·a – gesuchte Größe als x eingeben
Local zzmo,zzu,zzr1,zzr2,zzr3
zzmo:=setMode(5,2)
zzu:=0
If string(zzf)="x" Then
zzu:=zzu+1
EndIf
If string(zzm)="x" Then
zzu:=zzu+1
EndIf
If string(zza)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzm)/="x" Then
If zzm<=0 Then
Return "Fehler: die Masse m muss größer als 0 sein"
EndIf
EndIf
zzr1:=zzf
zzr2:=zzm
zzr3:=zza
If string(zzf)="x" Then
zzr1:=zzm*zza
ElseIf string(zzm)="x" Then
If zza=0 Then
Return "Fehler: a darf nicht 0 sein (m = F/a ist dann nicht bestimmt)"
EndIf
zzr2:=zzf/zza
If zzr2<=0 Then
Return "Fehler: m = F/a wäre nicht positiv (F und a brauchen dasselbe Vorzeichen, F ≠ 0)"
EndIf
Else
zzr3:=zzf/zzm
EndIf
Return ["F",zzr1;"m",zzr2;"a",zzr3]
EndFunc
