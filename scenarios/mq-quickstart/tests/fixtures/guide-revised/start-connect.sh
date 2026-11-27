#!/usr/lpp/IBM/foz/v1r1/bin/bash
cd /u/kafconn/confluent/confluent-connect-8.1.0-zOS/bin || exit 1
exec ./connect-distributed ../etc/kafka/connect-distributed.properties
