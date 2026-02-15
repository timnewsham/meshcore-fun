# meshcore fun

This repo has scripts I'm goofing around with while playing with MeshCore.

## `ping_contacts.py`

This script will periodically ping all known contacts and keep a log of the signal strength.
It also sends the information to the public channel while it goes.  This might be noisy if you
have an active meshcore, but I'm using this in an area where meshcore is not yet widely connected.

```
$ python3 -m venv venv
$ source venv/bin/activate
$ pip3 install -r requirements.txt
$ export ADDR="Your Radio's BTE Name Like Meshcore-foobar"
$ export PIN="654321"
$ ./ping_contacts.py
```
