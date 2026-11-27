//KAFCONN  PROC
//CONNECT  EXEC PGM=BPXBATCH,REGION=0M,TIME=NOLIMIT,
//             PARM='PGM /usr/lpp/IBM/foz/v1r1/bin/bash /u/kafconn/conflue
//             nt/start-connect.sh'
//STDENV   DD PATH='/u/kafconn/config/connect.env',PATHOPTS=(ORDONLY)
//STEPLIB  DD DSN=CSQ.SCSQAUTH,DISP=SHR
//         DD DSN=CSQ.SCSQANLE,DISP=SHR
//STDOUT   DD PATH='/u/kafconn/logs/connect.out',
//            PATHOPTS=(OWRONLY,OCREAT,OAPPEND),PATHMODE=(SIRUSR,SIWUSR)
//STDERR   DD PATH='/u/kafconn/logs/connect.err',
//            PATHOPTS=(OWRONLY,OCREAT,OAPPEND),PATHMODE=(SIRUSR,SIWUSR)
//         PEND
