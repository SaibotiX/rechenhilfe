## name: dichte
## gruppe: 24
## syntax: dichte(ρ,m,V)
## kurz: Dichte ρ=m/V – gesuchte Größe als x eingeben
## param: ρ | Dichte (z. B. in g/cm³ oder kg/m³) | x
## param: m | Masse (z. B. in g oder kg) | 540
## param: V | Volumen (z. B. in cm³ oder m³) | 200
## beispiel: dichte(x,540,200)
## hinweis: Einheiten passend wählen: g und cm³ ergeben g/cm³, kg und m³ ergeben kg/m³. Alle Werte > 0.
Define LibPub dichte(zzrho,zzm,zzvo)=Func
©dichte(ρ,m,V): Dichte ρ=m/V – gesuchte Größe als x eingeben
Local zzmo,zzu,zza,zzb,zzc
zzmo:=setMode(5,2)
zzu:=0
If string(zzrho)="x" Then
zzu:=zzu+1
EndIf
If string(zzm)="x" Then
zzu:=zzu+1
EndIf
If string(zzvo)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzrho)/="x" Then
If zzrho<=0 Then
Return "Fehler: die Dichte ρ muss größer als 0 sein"
EndIf
EndIf
If string(zzm)/="x" Then
If zzm<=0 Then
Return "Fehler: die Masse m muss größer als 0 sein"
EndIf
EndIf
If string(zzvo)/="x" Then
If zzvo<=0 Then
Return "Fehler: das Volumen V muss größer als 0 sein"
EndIf
EndIf
zza:=zzrho
zzb:=zzm
zzc:=zzvo
If string(zzrho)="x" Then
zza:=zzm/zzvo
ElseIf string(zzm)="x" Then
zzb:=zzrho*zzvo
Else
zzc:=zzm/zzrho
EndIf
Return ["ρ",zza;"m",zzb;"V",zzc]
EndFunc
