## name: kostenkehre
## gruppe: 23
## syntax: kostenkehre(K,x)
## kurz: Kostenkehre: Stellen x > 0, an denen K''(x) das Vorzeichen wechselt
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: x | Mengenvariable | x
## beispiel: kostenkehre(x^3-12*x^2+60*x+98,x)
## hinweis: Links der Kostenkehre ist der Kostenverlauf degressiv (K''<0), rechts progressiv (K''>0). Dezimalwerte.
Define LibPub kostenkehre(zzk,zzv)=Func
©kostenkehre(K,x): Stellen x > 0, an denen K'' das Vorzeichen wechselt
Local zzmo,zzq,zzk2,zzs,zzl,zzn,zzi,zzj,zzx,zzc,zzr,zzt,zzw,zzh,zzu,zzf
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzk2:=derivative(zzk,zzv,2)
zzs:=string(zzk2)
If zzs="0" or zzs="0." Then
Return "Keine Kostenkehre: K''(x) = 0 für alle x (K ist linear)"
EndIf
zzl:=zeros(zzk2,zzv)
zzn:=dim(zzl)
zzc:=0
zzf:=0
zzr:={0}
For zzi,1,zzn
zzx:=approx(zzl[zzi])
If getType(zzx)/="NUM" Then
Return "Fehler: Stellen nicht als Zahlen bestimmbar (weitere Variablen im Term oder unendlich viele Lösungen)"
EndIf
If zzx>=0 Then
zzf:=1
EndIf
If zzx>0 Then
zzh:=10^(0-5)*max(1,abs(zzx))
zzu:=approx(seq(zzk2,zzv,zzx-zzh,zzx+1.5*zzh,zzh))
zzt:=zzu[1]*zzu[3]
If getType(zzt)="NUM" Then
If zzt<0 Then
zzc:=zzc+1
If zzc=1 Then
zzr:={zzx}
Else
zzr:=augment(zzr,{zzx})
EndIf
EndIf
EndIf
EndIf
EndFor
If zzc=0 Then
zzs:=""
zzw:=approx(limit(zzk2,zzv,1))
If getType(zzw)="NUM" Then
If zzw>0 Then
zzs:=" (K'' > 0: progressiver Kostenverlauf)"
ElseIf zzw<0 Then
zzs:=" (K'' < 0: degressiver Kostenverlauf)"
EndIf
EndIf
If zzf=0 Then
Return "Keine Kostenkehre: K''(x) = 0 hat keine Lösung x ≥ 0"&(zzs)
EndIf
Return "Keine Kostenkehre: K''(x) wechselt für x > 0 nicht das Vorzeichen"&(zzs)
EndIf
For zzi,1,zzc-1
For zzj,1,zzc-zzi
If zzr[zzj]>zzr[zzj+1] Then
zzt:=zzr[zzj]
zzr[zzj]:=zzr[zzj+1]
zzr[zzj+1]:=zzt
EndIf
EndFor
EndFor
Return zzr
EndFunc
