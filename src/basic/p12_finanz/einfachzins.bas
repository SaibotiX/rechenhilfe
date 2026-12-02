## name: einfachzins
## gruppe: 21
## syntax: einfachzins(K0,i,n,Kn)
## kurz: Einfache Verzinsung Kn=K0·(1+i·n) – gesuchte Größe als x eingeben
## param: K0 | Anfangskapital | 1000
## param: i | Jahreszinssatz (0.03 = 3 %) | 0.03
## param: n | Laufzeit in Jahren (7 Monate: 7/12) | 5
## param: Kn | Endkapital nach n Jahren | x
## beispiel: einfachzins(1000,0.03,5,x)
## hinweis: Bei einfacher Verzinsung werden die Zinsen nicht mitverzinst. Zinseszinsen: zinseszins
Define LibPub einfachzins(zzk0,zzi,zzn,zzkn)=Func
©einfachzins(K0,i,n,Kn): Kn=K0·(1+i·n) – gesuchte Größe = x
Local zzmo,zzu,zza,zzb,zzc,zzd
zzmo:=setMode(5,2)
zzu:=0
If string(zzk0)="x" Then
zzu:=zzu+1
EndIf
If string(zzi)="x" Then
zzu:=zzu+1
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzkn)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zzk0
zzb:=zzi
zzc:=zzn
zzd:=zzkn
If string(zzkn)="x" Then
zzd:=zzk0*(1+zzi*zzn)
ElseIf string(zzk0)="x" Then
If 1+zzi*zzn=0 Then
Return "Fehler: 1+i·n ist 0 – K0 ist nicht bestimmt"
EndIf
zza:=zzkn/(1+zzi*zzn)
ElseIf string(zzi)="x" Then
If zzk0=0 Then
Return "Fehler: K0 darf nicht 0 sein, wenn i gesucht ist"
EndIf
If zzn=0 Then
Return "Fehler: n darf nicht 0 sein, wenn i gesucht ist"
EndIf
zzb:=(zzkn/zzk0-1)/zzn
Else
If zzk0=0 Then
Return "Fehler: K0 darf nicht 0 sein, wenn n gesucht ist"
EndIf
If zzi=0 Then
Return "Fehler: i darf nicht 0 sein, wenn n gesucht ist (ohne Zinsen ändert sich K nicht)"
EndIf
zzc:=(zzkn/zzk0-1)/zzi
If zzc<0 Then
Return "Fehler: n wäre negativ – Kn und K0 passen nicht zu diesem Zinssatz"
EndIf
EndIf
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd;"Zinsen Kn-K0",zzd-zza]
EndFunc
