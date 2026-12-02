## name: matprodukt
## gruppe: 12
## syntax: matprodukt(A,B)
## kurz: Matrixprodukt A·B – oder Erklärung, warum es A·B nicht gibt
## param: A | linke Matrix (oder Zahl k für k·B) | [-1,2;4,0;3,1]
## param: B | rechte Matrix (Liste {…} = Spaltenvektor) | [1,2;0,1]
## beispiel: matprodukt([-1,2;4,0;3,1],[1,2;0,1])
## hinweis: A·B gibt es nur, wenn A so viele Spalten hat wie B Zeilen. Reihenfolge beachten: A·B ist meist nicht B·A.
Define LibPub matprodukt(zza,zzb)=Func
©matprodukt(A,B): Matrixprodukt A·B (oder Grund, warum es A·B nicht gibt)
Local zzmo,zzs,zzt,zzd,zze,zzi,zzu,zzv,zzs1,zzs2,zzh
zzs:=left(string(zza),1)
zzt:=left(string(zzb),1)
If zzs/="[" and zzs/="{" and zzt/="[" and zzt/="{" Then
Return "Fehler: A und B sind beide Zahlen - mindestens einer muss eine Matrix sein"
EndIf
zzu:=zza
If zzs="{" Then
zzd:=dim(zza)
zze:=zza[1]
zzu:=[zze]
For zzi,2,zzd
zze:=zza[zzi]
zzu:=colAugment(zzu,[zze])
EndFor
EndIf
zzv:=zzb
If zzt="{" Then
zzd:=dim(zzb)
zze:=zzb[1]
zzv:=[zze]
For zzi,2,zzd
zze:=zzb[zzi]
zzv:=colAugment(zzv,[zze])
EndFor
EndIf
If zzs/="[" and zzs/="{" Then
Return zza*zzv
EndIf
If zzt/="[" and zzt/="{" Then
Return zzu*zzb
EndIf
If colDim(zzu)/=rowDim(zzv) Then
zzmo:=setMode(5,1)
zzs1:=string(exact(rowDim(zzu)))&" × "&string(exact(colDim(zzu)))
zzs2:=string(exact(rowDim(zzv)))&" × "&string(exact(colDim(zzv)))
zzh:=""
If colDim(zzv)=rowDim(zzu) Then
zzh:=" (B·A gibt es dagegen: Typ "&string(exact(rowDim(zzv)))&" × "&string(exact(colDim(zzu)))&")"
EndIf
Return "Fehler: A·B gibt es nicht. A ist "&(zzs1)&", B ist "&(zzs2)&" - die Spaltenzahl von A ("&string(exact(colDim(zzu)))&") muss gleich der Zeilenzahl von B ("&string(exact(rowDim(zzv)))&") sein"&(zzh)
EndIf
Return zzu*zzv
EndFunc
