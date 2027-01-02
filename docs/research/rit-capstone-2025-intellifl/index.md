---
description: The 2025 RIT capstone that Phalanx grew out of, with its poster and final report.
---

# RIT capstone 2025: InteFL

**Title:** Enhancing the InteFL Federated Learning Framework

**Author:** AJ Barea, Rochester Institute of Technology (`ajb6289@rit.edu`)

**Venue:** Fall 2025 Graduate Capstone Poster Session (MS/SE & MS/DS), RIT Golisano College of Computing and Information Sciences

**Date:** Wednesday, December 10, 2025, 10:00 AM to 12:00 PM

**Location:** Student Innovation Hall 1600 Atrium, RIT, Rochester, NY

**Downloads:**

- [Poster (PDF)](intellifl-poster.pdf): the final version presented on Dec 10
- [Final Report (PDF)](intellifl-report.pdf)
- [Poster, all 3 iterations (PDF)](intellifl-poster-iterations.pdf): see the note below

<img src="intellifl-poster.jpg" class="research-poster" width="1500" height="844" alt="InteFL capstone poster">

## Summary

Capstone contribution to **InteFL**, a federated learning execution and
research framework built on Flower. Focus areas: stabilizing Ray-backed
simulation on Windows, tightening the strategy / attack / defense layer for
experimentation, and shaping the dataset and partitioning surface so
researchers can iterate on FL experiments without fighting the tooling.

## Poster iterations

The [three-iteration PDF](intellifl-poster-iterations.pdf) holds the
three versions in order, one per page:

1. **Text-heavy draft (page 1):** leaned on prose for technical depth;
   sacrificed visual hierarchy.
2. **Picture-heavy draft (page 2):** swung the other way with dense imagery;
   lost narrative thread.
3. **Final (page 3):** balanced version presented on Dec 10. Also available
   as a standalone clean download [above](intellifl-poster.pdf) and used as
   the preview image on this page.

Together they show the trade between text and pictures on a one-page poster.

## Project lineage

This capstone was a team project that went through two names:

1. **InteFL:** the capstone project. It was renamed late, after another
   research group was found to have already published under its original
   name. The rename came too close to the deadline to reflow the submitted
   poster and report, which is why both artifacts here still carry the
   earlier name.
2. **Phalanx-FL:** what one of its authors built afterwards. It is written from
   scratch for current Flower (1.42), and uses Flower's own parts where the
   capstone had workarounds: `flwr-datasets` for splitting the data, and the
   `ServerApp` and `ClientApp` layout.

See the [home page](../../index.md) for what Phalanx does today.
