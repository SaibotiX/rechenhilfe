## name: hoehensatz
## gruppe: 6
## syntax: hoehensatz(p,q,hc)
## kurz: Höhensatz hc²=p·q im rechtwinkeligen Dreieck: gesuchte Größe = x
## param: p | Hypotenusenabschnitt p (bei Kathete a) | 4
## param: q | Hypotenusenabschnitt q (bei Kathete b) | 9
## param: hc | Höhe auf die Hypotenuse | x
## beispiel: hoehensatz(4,9,x)
Define LibPub hoehensatz(zzp,zzq,zzh)=Func
©hoehensatz(p,q,hc): Höhensatz hc²=p·q; gesuchte Größe = x
Local zzu,zza,zzb,zzc,zzd
zzu:=0
If string(zzp)="x" Then
zzu:=zzu+1
EndIf
If string(zzq)="x" Then
zzu:=zzu+1
EndIf
If string(zzh)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zzp
zzb:=zzq
zzc:=zzh
If string(zzh)="x" Then
If approx(zzp)<=0 or approx(zzq)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzc:=sqrt(zzp*zzq)
ElseIf string(zzp)="x" Then
If approx(zzq)<=0 or approx(zzh)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zza:=zzh^2/zzq
Else
If approx(zzp)<=0 or approx(zzh)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzb:=zzh^2/zzp
EndIf
zzd:=zza+zzb
Return ["Abschnitt p",zza;"Abschnitt q",zzb;"Höhe hc",zzc;"Hypotenuse c",zzd;"Kathete a",sqrt(zzd*zza);"Kathete b",sqrt(zzd*zzb);"Fläche A",zzd*zzc/2]
EndFunc
