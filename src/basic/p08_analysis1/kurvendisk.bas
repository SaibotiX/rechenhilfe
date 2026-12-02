## name: kurvendisk
## gruppe: 16
## syntax: kurvendisk(f,x)
## kurz: Kurvendiskussion: f', f'', Nullstellen, f(0), Extrem- und Wendestellen
## param: f | Funktionsterm, z. B. x^3-6*x^2+9*x+2 | x^3-6*x^2+9*x+2
## param: x | Variable | x
## beispiel: kurvendisk(x^3-6*x^2+9*x+2,x)
## hinweis: Nur die x-Werte; y-Werte und Hoch-/Tiefpunkt mit extremstellen() und wendestellen(). Bogenmaß.
Define LibPub kurvendisk(zzf,zzv)=Func
©kurvendisk(f,x): f', f'', Nullstellen, f(0), Extremstellen, Wendestellen
Local zzmo,zzq,zzf1,zzf2,zzy0,zzc,zzg,zzs,zzr,zzl,zzk,zzn,zzi,zzj,zzt,zzok,zzx,zzart,zzdk,zzo,zzw,zzcnt,zzel,zzns,zzes,zzws,zzu,zzul
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzf1:=derivative(zzf,zzv)
zzf2:=derivative(zzf1,zzv)
zzmo:=setMode(4,2)
zzy0:=limit(zzf,zzv,0)
zzq:=approx(imag(zzy0))
zzmo:=setMode(4,1)
zzs:=string(zzy0)
zzok:=1
If zzs="undef" or inString(zzs,"∞")>0 Then
zzok:=0
ElseIf getType(zzq)="NUM" Then
If zzq/=0 Then
zzok:=2
EndIf
EndIf
If zzok=1 Then
zzy0:=limit(zzf,zzv,0)
zzs:=string(zzy0)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzy0:=approx(zzy0)
EndIf
ElseIf zzok=0 Then
zzy0:="nicht definiert"
Else
zzy0:="nicht reell definiert"
EndIf
zzns:="keine"
zzes:="keine"
zzws:="keine"
For zzc,0,2
If zzc=0 Then
zzg:=zzf
ElseIf zzc=1 Then
zzg:=zzf1
Else
zzg:=zzf2
EndIf
zzr:="keine"
zzq:=approx(zzg)
If getType(zzq)="NUM" Then
If zzc=0 and zzq=0 Then
zzr:="jede Zahl (f = 0)"
EndIf
Else
zzl:=zeros(zzg,zzv)
zzn:=dim(zzl)
If zzn>0 Then
zzk:=approx(zzl)
zzok:=1
For zzi,1,zzn
zzt:=zzk[zzi]
If getType(zzt)/="NUM" Then
zzok:=0
EndIf
EndFor
If zzok=0 Then
zzs:=string(zzl)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzl:=approx(zzl)
EndIf
zzr:=string(zzl)
If zzc>0 Then
zzr:=(zzr)&" (Kandidaten, nicht geprüft)"
EndIf
Else
For zzi,1,zzn-1
For zzj,1,zzn-zzi
If zzk[zzj]>zzk[zzj+1] Then
zzt:=zzk[zzj]
zzk[zzj]:=zzk[zzj+1]
zzk[zzj+1]:=zzt
zzt:=zzl[zzj]
zzl[zzj]:=zzl[zzj+1]
zzl[zzj+1]:=zzt
EndIf
EndFor
EndFor
If zzc=0 Then
zzs:=string(zzl)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzl:=approx(zzl)
EndIf
zzr:=string(zzl)
Else
zzcnt:=0
zzel:=0
zzu:=0
zzul:=0
For zzi,1,zzn
zzx:=zzl[zzi]
zzart:=2
zzdk:=zzg
zzo:=zzc+1
While zzo<=12 and zzart=2
zzdk:=derivative(zzdk,zzv)
zzw:=approx(limit(zzdk,zzv,zzx))
If getType(zzw)/="NUM" Then
zzo:=13
ElseIf abs(zzw)>10^(0-10) Then
zzart:=mod(zzo,2)
EndIf
zzo:=zzo+1
EndWhile
If (zzc=1 and zzart=0) or (zzc=2 and zzart=1) Then
zzcnt:=zzcnt+1
If zzcnt=1 Then
zzel:={zzx}
Else
zzel:=augment(zzel,{zzx})
EndIf
ElseIf zzart=2 Then
zzu:=zzu+1
If zzu=1 Then
zzul:={zzx}
Else
zzul:=augment(zzul,{zzx})
EndIf
EndIf
EndFor
If zzcnt>0 Then
zzs:=string(zzel)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzel:=approx(zzel)
EndIf
zzr:=string(zzel)
EndIf
If zzu>0 Then
zzs:=string(zzul)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzul:=approx(zzul)
EndIf
If zzcnt=0 Then
zzr:="nicht entscheidbar bei "&string(zzul)
Else
zzr:=(zzr)&" – nicht entscheidbar bei "&string(zzul)
EndIf
EndIf
EndIf
EndIf
EndIf
EndIf
If zzc=0 Then
zzns:=zzr
ElseIf zzc=1 Then
zzes:=zzr
Else
zzws:=zzr
EndIf
EndFor
Return ["f'(x)",zzf1;"f''(x)",zzf2;"Nullstellen",zzns;"y-Abschnitt f(0)",zzy0;"Extremstellen",zzes;"Wendestellen",zzws]
EndFunc
