#!/bin/sh
# يولّد auth.log فيه محاولات فاشلة وناجحة — بيانات وهمية للتدريب
L=/var/log/auth.log
: > $L
i=0
while [ $i -lt 40 ]; do
  echo "Jan  1 03:0$((i%10)):11 host sshd[10$i]: Failed password for root from 203.0.113.$((i%7+1)) port 5$i ssh2" >> $L
  i=$((i+1))
done
echo "Jan  1 03:22:44 host sshd[2001]: Accepted password for deploy from 203.0.113.9 port 4444 ssh2" >> $L
echo "Jan  1 03:23:10 host sudo: deploy : TTY=pts/0 ; PWD=/var/www ; USER=root ; COMMAND=/bin/sh" >> $L
