; scenery.s: the scenery's part of the hand-written code (translate.py includes it after scenery.txt's routines)

; for the console's own program, in another bank: entered with 8 bits
scenery_far:
    .a8
    jsr run_list_1_objects
    rtl
