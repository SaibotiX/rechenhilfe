## name: istorthogonal
## gruppe: 10
## syntax: istorthogonal(a,b)
## kurz: Prüft, ob a normal auf b steht (a·b = 0): true oder false
## param: a | Vektor als Liste, z. B. {2,3} | {2,3}
## param: b | Vektor als Liste, z. B. {-3,2} | {-3,2}
## beispiel: istorthogonal({2,3},{-3,2})
## hinweis: Rundungsfehler von Dezimalzahlen werden toleriert (a·b = 0 mit relativer Toleranz 10^-12)
Define LibPub istorthogonal(zza,zzb)=Func
©istorthogonal(a,b): true, wenn a normal auf b steht (a·b = 0)
Local zzd,zzi,zzj,zzu,zzv,zzba,zzbb,zzq,zzt
If left(string(zza),1)/="{" and left(string(zza),1)/="[" Then
Return "Fehler: a muss ein Vektor sein, z. B. {3,4}"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
zzu:=zza
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: a muss ein Vektor sein, z. B. {3,4}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zza[zzi,zzj]
EndFor
EndFor
EndIf
If left(string(zzb),1)/="{" and left(string(zzb),1)/="[" Then
Return "Fehler: b muss ein Vektor sein, z. B. {3,4}"
EndIf
zzd:=dim(zzb)
If getType(zzd)="NUM" Then
zzv:=zzb
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: b muss ein Vektor sein, z. B. {3,4}"
EndIf
zzv:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzv[zzi+zzj-1]:=zzb[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=dim(zzv) Then
Return "Fehler: a und b müssen gleich viele Komponenten haben"
EndIf
zzba:=sum(zzu^2)
zzbb:=sum(zzv^2)
zzq:=approx(zzba+zzbb)
If getType(zzq)/="NUM" Then
Return "Fehler: die Komponenten müssen Zahlen sein"
EndIf
If zzba=0 or zzbb=0 Then
Return "Fehler: orthogonal ist für den Nullvektor nicht definiert"
EndIf
zzt:=10^(0-12)*abs(approx(sqrt(zzba*zzbb)))
If abs(approx(sum(zzu*zzv)))<=zzt Then
Return true
EndIf
Return false
EndFunc
