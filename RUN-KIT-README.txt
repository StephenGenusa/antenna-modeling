ANTENNA MODELLING RUN KIT: WHAT TO TRANSFER, HOW TO INSTALL, HOW TO RUN
======================================================================

1. WHAT TO TRANSFER

   One file:   antenna-run-kit-XXXXXXXX.tar.gz   (about 60 MB)

   Nothing else. It holds the modelling code, the NEC engine's sources, the Python packages and this readme.

2. WHAT THE OTHER MACHINE NEEDS

   - Linux, 64-bit Intel or AMD.
   - Python 3.12, 3.13 or 3.14 as "python3" (3.11 works, but then one package is fetched from the internet).
   - A C++ compiler and the Python headers. On Ubuntu or Debian:
         sudo apt-get install build-essential python3-dev python3-venv
     If they are missing the kit says so and prints the exact command; it installs nothing itself unless you answer y.
   - 40 GB of free disk where you unpack it, 8 GB of memory.
   - No internet connection is needed when the above is in place.

3. INSTALL AND RUN (one command does both)

       tar xf antenna-run-kit-XXXXXXXX.tar.gz
       cd antenna-run-kit-XXXXXXXX
       python3 run_kit.py --cores 20

   --cores N   CPU cores to use, one model per core. Leave it out to use all but two.
   --nice      Run at the lowest CPU and disk priority, if the machine is doing other work.

   It builds the engine (about a minute), checks that this machine reproduces 60 reference antennas computed on
   the first machine, runs the unit tests, and then runs every sweep, one after another. It asks no questions.
   It stops only if a test fails, and says why.

   To keep it running after you log out:

       nohup python3 run_kit.py --cores 20 > kit.out 2>&1 &
       tail -f work/run.log          # watch it; Ctrl-C here stops only the watching

4. WHILE IT RUNS

       python3 run_kit.py status     # what is done, what is left, how many models are stored

   Stopping:    Ctrl-C (or: kill, a closed terminal, a reboot, a power cut). Everything finished is kept.
   Resuming:    run the same command again. No model is run twice.
   More or fewer cores:   stop it, then start it again with a different --cores.

5. HOW LONG, HOW MUCH

   About 600 core-hours: roughly 30 hours at 20 cores, 6 days at 4. An estimate from this machine's timings.
   About 20 GB of databases, and as much again for the backup copies it keeps beside them.

   Stage                                                   Models
   Vertical grid (quarter-wave, 5/8 and 3/4 wave, loaded)  125,112
   Choke check (the same antennas with ten choke and coax variants)   about 42,000
   Segmentation convergence, N6LF calibration, scoring     small
   EFHW pilot rows                                         240 + 87 twins
   EFHW matrix (ten bands, four soils)                     55,160 models, about 150,000 runs, about 5,000 twins
      40/20/15/10 m on the 63 ft wire, 17 m vertical; 80, 60, 30, 12 and 6 m each on its own half-wave wire
   EFHW revision rows, open-end twins                      about 11,000 runs, about 2,000 twins
   5/8 wave study rows                                     96
   EFHW counterpoise-length study                          about 1,200 runs, about 600 twins
   EFHW impedance against frequency and wire length        55,160
   5/8 and 3/4 wave rows again at finer segments, and a spread of the rest   about 14,000

6. WHEN IT SAYS "ALL STEPS DONE"

       python3 run_kit.py pack-results

   That writes results-XXXXXXXX.tar in the same directory. Carry that one file back.
   The same command packs whatever is there, finished or not, and says which it is.

7. BACK ON THE FIRST MACHINE (in the project directory)

       .venv/bin/python run_kit.py import-results results-XXXXXXXX.tar

   It checks the results against the code they were made with, keeps the old databases beside the new ones, and
   refuses anything incomplete.

8. IF SOMETHING GOES WRONG

   - Every message is also in work/run.log.
   - "STOPPED: preflight"            a missing system package, too little disk, or a file damaged in transfer.
   - "STOPPED: T2"                   this machine does not reproduce the reference antennas. Do not go on; bring
                                     back work/run.log.
   - "WARNING ... stored as errors"  a few models failed; they are tried again on the next start and listed at the end.
   - "WARNING ... outside a stop limit"  a few models gave a number outside a physical limit. They are stored and the
                                     run goes on; it pauses only if there are many (a fault, not an outlier).
   - "STOPPED: T6" at the very end   every model has been run and stored. T6 lists what a person must read before
                                     the results are used. Run pack-results and bring the file back as usual.
   - To start completely fresh: delete the work/ directory.
   - A REHEARSAL (run_kit.py --rehearse N) runs a few jobs of every stage to prove the kit. Its work/ directory holds
     no usable data and a real run refuses to start in it.
