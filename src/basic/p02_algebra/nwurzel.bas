## name: nwurzel
## gruppe: 3
## syntax: nwurzel(a,n)
## kurz: n-te Wurzel aus a (exakt), also a^(1/n)
## param: a | Zahl oder Term unter der Wurzel (Radikand) | 81
## param: n | Wurzelexponent (natürliche Zahl: 2, 3, 4, ...) | 4
## beispiel: nwurzel(81,4)
## hinweis: Ungerade Wurzeln aus negativen Zahlen ergeben die negative reelle Lösung, z. B. nwurzel(-8,3) = -2.
Define LibPub nwurzel(zza,zzn)=Func
©nwurzel(a,n): n-te Wurzel aus a, exakt (n = 2, 3, 4, ...)
Local zzk,zzt
zzk:=approx(zzn)
If getType(zzk)/="NUM" Then
Return "Fehler: n muss eine natürliche Zahl sein (1, 2, 3, ...)"
EndIf
If zzk<1 or fPart(zzk)/=0 Then
Return "Fehler: n muss eine natürliche Zahl sein (1, 2, 3, ...)"
EndIf
zzk:=exact(zzn)
zzt:=approx(zza)
If getType(zzt)="NUM" Then
If zzt<0 Then
If mod(zzk,2)=0 Then
Return "Fehler: gerade Wurzel aus einer negativen Zahl ist nicht reell"
EndIf
Return 0-(0-zza)^(1/zzk)
EndIf
EndIf
Return zza^(1/zzk)
EndFunc
