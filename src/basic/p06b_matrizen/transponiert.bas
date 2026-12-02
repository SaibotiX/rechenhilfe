## name: transponiert
## gruppe: 12
## syntax: transponiert(A)
## kurz: Transponierte Matrix A^T: Zeilen und Spalten vertauscht
## param: A | Matrix, z. B. [1,2,3;4,5,6] | [1,2,3;4,5,6]
## beispiel: transponiert([1,2,3;4,5,6])
## hinweis: Die i-te Zeile von A wird die i-te Spalte von A^T. Eine Liste {…} (Spaltenvektor) wird zum Zeilenvektor.
Define LibPub transponiert(zza)=Func
©transponiert(A): transponierte Matrix A^T (Zeilen werden Spalten)
Local zzd,zze,zzi,zzj,zzr,zzt
If getType(zza)="NUM" Then
Return "Fehler: A muss eine Matrix sein, z. B. [1,2,3;4,5,6]"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
zze:=zza[1]
zzt:=[zze]
For zzi,2,zzd
zze:=zza[zzi]
zzt:=augment(zzt,[zze])
EndFor
Return zzt
EndIf
zze:=zza[1,1]
zzt:=[zze]
For zzi,2,zzd[1]
zze:=zza[zzi,1]
zzt:=augment(zzt,[zze])
EndFor
For zzj,2,zzd[2]
zze:=zza[1,zzj]
zzr:=[zze]
For zzi,2,zzd[1]
zze:=zza[zzi,zzj]
zzr:=augment(zzr,[zze])
EndFor
zzt:=colAugment(zzt,zzr)
EndFor
Return zzt
EndFunc
