## name: inverse
## gruppe: 12
## syntax: inverse(A)
## kurz: Inverse Matrix A^-1 (A quadratisch, det(A) nicht 0)
## param: A | quadratische Matrix, z. B. [2,1;5,3] | [2,1;5,3]
## beispiel: inverse([2,1;5,3])
## hinweis: Probe: A·A^-1 = A^-1·A = E. Ist det(A) = 0, gibt es keine Inverse.
Define LibPub inverse(zza)=Func
©inverse(A): inverse Matrix A^-1 (A quadratisch und det(A) nicht 0)
Local zzmo,zzd,zzt
If getType(zza)="NUM" Then
Return "Fehler: A muss eine quadratische Matrix sein, z. B. [2,1;5,3]"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
Return "Fehler: A muss eine quadratische Matrix in eckigen Klammern sein, z. B. [2,1;5,3]"
EndIf
If zzd[1]/=zzd[2] Then
zzmo:=setMode(5,1)
Return "Fehler: A ist "&string(exact(zzd[1]))&" × "&string(exact(zzd[2]))&" und nicht quadratisch - nur quadratische Matrizen haben eine Inverse"
EndIf
zzt:=det(zza)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: det(A) = 0, A ist nicht invertierbar (singulär) - es gibt keine Inverse"
EndIf
EndIf
Return zza^(0-1)
EndFunc
