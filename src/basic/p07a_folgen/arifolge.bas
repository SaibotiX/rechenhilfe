## name: arifolge
## gruppe: 13
## syntax: arifolge(a1,d,n,an)
## kurz: Arithmetische Folge an=a1+(n-1)·d – gesuchte Größe als x eingeben
## param: a1 | erstes Glied a1 | 800
## param: d | Differenz d = a(n+1) - a(n) | 800
## param: n | Nummer n des Glieds (natürliche Zahl ab 1) | 12
## param: an | n-tes Glied an | x
## beispiel: arifolge(800,800,12,x)
## hinweis: Zählung ab n = 1 (a1 = erstes Glied). sn = Summe der ersten n Glieder. Für n auch das Symbol n möglich: allgemeines Glied
Define LibPub arifolge(zza1,zzd,zzn,zzan)=Func
©arifolge(a1,d,n,an): an=a1+(n-1)·d – gesuchte Größe als x eingeben
Local zzu,zza,zzb,zzc,zze,zzt,zzw
zzu:=0
If string(zza1)="x" Then
zzu:=zzu+1
EndIf
If string(zzd)="x" Then
zzu:=zzu+1
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzan)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzn)/="x" Then
zzt:=approx(zzn)
If getType(zzt)="NUM" Then
If zzt<1 or fPart(zzt)/=0 Then
Return "Fehler: n muss eine natürliche Zahl ≥ 1 sein (Nummer des Glieds)"
EndIf
EndIf
EndIf
zza:=zza1
zzb:=zzd
zzc:=zzn
zze:=zzan
If string(zzan)="x" Then
zze:=zza1+(zzn-1)*zzd
ElseIf string(zza1)="x" Then
zza:=zzan-(zzn-1)*zzd
ElseIf string(zzd)="x" Then
zzt:=approx(zzn)
If getType(zzt)="NUM" Then
If zzt=1 Then
Return "Fehler: für n = 1 ist d nicht bestimmbar (es gilt immer a1 = an)"
EndIf
EndIf
zzb:=(zzan-zza1)/(zzn-1)
Else
zzt:=approx(zzd)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: für d = 0 sind alle Glieder gleich, n ist nicht bestimmbar"
EndIf
EndIf
zzc:=(zzan-zza1)/zzd+1
zzt:=approx(zzc)
If getType(zzt)="NUM" Then
zzw:=round(zzt,0)
If abs(zzt-zzw)>10^(0-9)*abs(zzw) or zzw<1 Then
Return "Fehler: an ist kein Glied dieser Folge (n = "&string(zzt)&" ist keine natürliche Zahl ≥ 1)"
EndIf
zzc:=exact(zzw)
EndIf
EndIf
Return ["a1",zza;"d",zzb;"n",zzc;"an",zze;"sn",zzc*(zza+zze)/2]
EndFunc
