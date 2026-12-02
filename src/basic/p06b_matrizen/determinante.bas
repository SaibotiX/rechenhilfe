## name: determinante
## gruppe: 12
## syntax: determinante(A)
## kurz: Determinante det(A) einer quadratischen Matrix
## param: A | quadratische Matrix, z. B. [1,2,3;0,1,4;5,6,0] | [1,2,3;0,1,4;5,6,0]
## beispiel: determinante([1,2,3;0,1,4;5,6,0])
## hinweis: det(A) = 0 heißt: A hat keine Inverse, das LGS A·x = b hat keine oder unendlich viele Lösungen.
Define LibPub determinante(zza)=Func
©determinante(A): Determinante det(A) einer quadratischen Matrix
Local zzmo,zzd
If getType(zza)="NUM" Then
Return "Fehler: A muss eine quadratische Matrix sein, z. B. [2,1;5,3]"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
Return "Fehler: A muss eine quadratische Matrix in eckigen Klammern sein, z. B. [2,1;5,3]"
EndIf
If zzd[1]/=zzd[2] Then
zzmo:=setMode(5,1)
Return "Fehler: A ist "&string(exact(zzd[1]))&" × "&string(exact(zzd[2]))&" und nicht quadratisch - nur quadratische Matrizen haben eine Determinante"
EndIf
Return det(zza)
EndFunc
