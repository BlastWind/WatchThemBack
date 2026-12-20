import csv, sys
D = "/Users/andrew.chen/repos/TrackVA/.claude/worktrees/plan-2026-12-20/data/money/merge_second_pass/names/"
# picks judged by hand; reason "" means "clean, most dollars"
P = """
367 1 org; PAC minority
368 1 PAC nearly all money
369 1
370 1
371 1
372 1
373 1
374 1
375 1 PAC nearly all money
376 1
377 1
378 1
379 1
380 1
381 2 lowercase 'of'
382 1
383 1 PAC minority
384 2 tie; full form
385 1
386 1
387 2 complete name
388 1
389 1
390 1 PAC nearly all money
391 1
392 1
393 1
394 1
395 1
396 1
397 2 PAC not nearly all; org name
398 1
399 1
400 1
401 1
402 1
403 1
404 1
405 2 slot 1 corrupt apostrophe
406 1 PAC not nearly all; org name
407 1
408 1
409 1 org; PAC minority
410 1
411 2 slot 1 all caps
412 1
413 2 proper case, full name
414 1 PAC ~82% of money
415 1
416 2 complete name with 2/19, no typo
417 1
418 1
419 2 slot 1 joins two names
420 1
421 1
422 1
423 1
424 1 PAC ~87% of money
425 2 PAC ~70%; org name
426 3 Virginia spelled out
427 1 PAC ~85% of money
428 3 complete name
429 1
430 1
431 3 complete, punctuated
432 1 PAC ~83% of money
433 1
434 1
435 1
436 1
437 1
438 1
439 1 PAC nearly all money
440 2 PAC ~67%; org name
441 1
442 1
443 1
444 1
445 2 slot 1 all caps, cut
446 2 no parenthetical
447 1
448 1
449 1
450 1
451 5 PAC ~73%; org name
452 1
453 3 PAC ~79%; org name
454 2 PAC minority; org name
455 2 title case
456 1
457 1
458 1 COPE ~88% of money
459 1 both misspell; most dollars
460 1
461 2 complete casino name
462 1
463 1
464 1
465 1
466 2 apostrophe correct
467 1 PAC ~65%; org name
468 1
469 1 all misspell; most dollars
470 1 PAC nearly all money
471 1
472 1 PAC ~86% of money
473 1
474 1
475 1
476 2 PAC ~71%; org name
477 1 PAC nearly all money
478 1
479 1
480 1
481 1
482 1
483 2 PAC ~73%; org name
484 1
485 1
486 2 lowercase 'for'
487 2 PAC half; org name
488 1
489 1
490 1
491 1
492 1
493 1
494 1
495 1
496 1 PAC ~89% of money
497 2 PAC minority; org name
498 1
499 1
500 1 PAC ~75%; org name
501 1
502 1
503 1
504 1
505 1 PAC minority; org name
506 2 lowercase 'for'
507 1
508 1
509 1
510 1
511 1
512 1
513 1
514 1
515 2 correct hyphen, full
516 2 Association spelled out
517 2 COPE ~69%; org name
518 1
519 1
520 1
521 2 slot 1 has stray code
522 1
523 1
524 1
525 1
526 1
527 1
528 2 Inc. punctuated
529 1
530 1
531 1
532 1
533 1
534 1
535 2 PAC ~76%; org name
536 1
537 2 PAC ~63%; org name
538 1
539 1
540 1
541 1
542 1 PAC nearly all money
543 1
544 1 PAC ~86% of money
545 1
546 1
547 2 PAC ~75%; org name
548 1
549 1
550 1
551 1
552 1
553 1
554 1
555 1
556 1
557 1
558 3 plural, complete
559 1
560 1
561 3 correct hyphen
562 1
563 1
564 1
565 1
566 1
567 1
568 1
569 1
570 1
571 1 PAC ~90% of money
572 1
573 2 tie; fuller name
574 1
575 2 PAC ~70%; org name
576 2 not abbreviated
577 1
578 1
579 1
580 2 PAC ~60%; org name
581 1
582 1
583 1
584 1
585 2 slot 1 cut-off FBO
586 2 tie; Inc. punctuated
587 1
588 1
589 1
590 1
591 1
592 1
593 1
594 1
595 1
596 1
597 1
598 1 PAC nearly all money
599 1 PAC ~69%; org name
600 1 PAC minority; org name
601 1
602 3 PAC ~56%; committee name
603 1
604 2 not abbreviated
605 1
606 2 lowercase 'for'
607 1
608 3 PAC ~63%; org name
609 1
610 5 slot 1 lacks Association
611 1 PAC nearly all money
612 2 PAC ~70%; org name
613 1
614 1 PAC ~89% of money
615 2 PAC ~72%; org name
616 1 PAC ~85% of money
617 1
618 1 both misspell; most dollars
619 1
620 1
621 1
622 1
623 1
624 1 AFSCME widely known
625 1
626 1
627 1
628 1
629 2 Virginia spelled out
630 1
631 3 org; AIA spelled out
632 1
633 4 PAC; no parenthetical
634 1
635 1
636 1
637 3 PAC ~78%; org name
638 2 tie; Inc form
639 2 PAC ~79%; org name
640 1
641 1
642 1
643 1
644 2 PAC ~47%; org name
645 1
646 2 NoVA proper case
647 1
648 3 PAC ~77%; only org spelling
649 1
650 1
651 1
652 1 PAC nearly all money
653 1
654 1
655 4 PAC ~84%; HBAV spelled out
656 1
657 1
658 1
659 1
660 1
661 1
662 1
663 1
664 2 PAC ~76%; org name
665 7 PAC ~54%; full org name
666 2 PAC ~67%; org name
667 1
668 1
669 1
670 2 initial punctuated
671 1
672 1
673 1
674 1
675 1
676 2 PAC ~62%; org name
677 1
678 1
679 2 tie; hyphenated
680 2 slot 1 caps INC
681 1
682 1
683 1
684 1 PAC nearly all money
685 8 Virginia spelled out
686 1
687 1
688 1
689 1
690 1
691 1
692 8 full formal name
693 1
694 1 PAC nearly all money
695 1
696 1
697 2 lowercase 'for'
698 1
699 1
700 2 tie; Inc. punctuated
701 1
702 2 tie; fuller name
703 1
704 1
705 2 proper case, full
706 1
707 1
708 1
709 1
710 2 apostrophe correct
711 1
712 1 PAC nearly all money
713 2 lowercase 'for'
714 1
715 1 PAC nearly all money
716 1
717 2 no account suffix
718 1
719 1 PAC minority; org name
720 1 PAC minority; org name
721 2 Company spelled out
722 2 lowercase 'for'
723 2 tie; LLC included
724 1 PAC minority; org name
725 1
726 1
727 5 PAC ~79%; org name
728 1
729 1
730 1
731 1
732 1
"""
picks = {}
for line in P.strip().splitlines():
    num, pick, *reason = line.split(" ", 2)
    item = "i%04d" % int(num)
    assert item not in picks, item
    picks[item] = (int(pick), reason[0] if reason else "clean, most dollars")
rows = list(csv.DictReader(open(D + "work/batch_02.csv", newline="")))
assert len(rows) == 366 and set(r["item"] for r in rows) == set(picks), set(picks) ^ set(r["item"] for r in rows)
with open(D + "rater_2/batch_02.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "pick", "reason"])
    for r in rows:
        p, why = picks[r["item"]]
        assert r[f"name_{p}"].strip(), (r["item"], p)
        w.writerow([r["item"], p, why])
print(sum(p == 1 for p, _ in picks.values()), "of", len(picks), "pick 1")
