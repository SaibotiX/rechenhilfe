## name: expwachstuma
## gruppe: 15
## syntax: expwachstuma(N0,a,t,Nt)
## kurz: Exponentiell N(t)=N0·a^t (Änderungsfaktor a), gesuchte Größe als x
## param: N0 | Bestand zur Zeit t=0 (größer als 0) | 200
## param: a | Änderungsfaktor pro Zeiteinheit (1.05 = +5 %, 0.9 = −10 %) | 1.05
## param: t | Zeit | 10
## param: Nt | Bestand N(t) zur Zeit t (größer als 0) | x
## beispiel: expwachstuma(200,1.05,10,x)
## hinweis: a>1 Wachstum, 0<a<1 Abnahme; Prozentsatz p: a=1+p bzw. a=1−p (5 % = 0.05)
Define LibPub expwachstuma(zzn0,zza,zzt,zznt)=Func
©expwachstuma(N0,a,t,Nt): N(t)=N0·a^t – gesuchte Größe als x eingeben
Local zzmo,zzu,zzneg,zzw,zzq,zzc,zzd,zzl
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzn0)="x" Then
zzu:=zzu+1
Else
If zzn0<=0 Then
zzneg:=1
EndIf
EndIf
If string(zza)="x" Then
zzu:=zzu+1
Else
If zza<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If string(zznt)="x" Then
zzu:=zzu+1
Else
If zznt<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: N0, a und N(t) müssen größer als 0 sein"
EndIf
zzw:=zzn0
zzq:=zza
zzc:=zzt
zzd:=zznt
If string(zznt)="x" Then
zzd:=zzn0*zza^zzt
ElseIf string(zzn0)="x" Then
zzw:=zznt/zza^zzt
ElseIf string(zza)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (a ist dann nicht bestimmt)"
EndIf
zzq:=(zznt/zzn0)^(1/zzt)
Else
If zza=1 Then
Return "Fehler: a darf nicht 1 sein (der Bestand ändert sich dann nicht)"
EndIf
zzc:=ln(zznt/zzn0)/ln(zza)
EndIf
zzl:=ln(zzq)
If zzl>0 Then
Return ["N0",zzw;"a",zzq;"t",zzc;"N(t)",zzd;"λ=ln(a)",zzl;"Änderung p in %",(zzq-1)*100;"Verdopplungszeit",ln(2)/zzl]
ElseIf zzl<0 Then
Return ["N0",zzw;"a",zzq;"t",zzc;"N(t)",zzd;"λ=ln(a)",zzl;"Änderung p in %",(zzq-1)*100;"Halbwertszeit",ln(2)/(0-zzl)]
EndIf
Return ["N0",zzw;"a",zzq;"t",zzc;"N(t)",zzd;"λ=ln(a)",zzl;"Änderung p in %",(zzq-1)*100]
EndFunc
