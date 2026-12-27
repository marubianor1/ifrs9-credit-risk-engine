# Mortgage credit risk research programme

**Dynamic, Explainable and Uncertainty-Aware Credit Risk Modelling for Mortgage Portfolios under Macroeconomic Shifts.**

Can hybrid statistical and machine learning models improve lifetime credit risk estimation, probability calibration and expected credit loss robustness under changing macroeconomic conditions?

This is a decision guide for the Freddie Mac research portfolio. Evidence cut is 22 December 2026 at repository commit `3fe2298`. The review covers 2023–2026 journal issues with selected earlier methodological and institutional context. It extends the [original agenda](../research_agenda.md), [audit](../research_audit.md) and [governance register](../model_governance.md). The [research log](../research_log.md) remains the chronological record.

## How to use the collection

1. Read the [narrative review](literature_review.md) for transfer assumptions and distinctions between accounting and prudential uses. Look up source keys in the [matrix](literature_matrix.csv) or [BibTeX catalogue](bibliography.bib).
2. Check [implementation evidence and gaps](research_gaps.md) before proposing a new method. Start with the [roadmap](research_roadmap.md) and follow the corresponding R1–R10 [experiment design](experimental_design.md).
3. For every new method add a unique reference key, evidence grade, decision and reproducible source link. Preserve prior conclusions with dates. Version the proposed design before fitting. Freeze the baseline and record failures and exclusions as well as improvements.
4. Keep research outputs separate from accepted inputs. Passing a research screen permits independent review only. E08 remains blocked. A change in use requires a documented decision, independent challenge and traceable reconciliation.

## Evidence conventions

This targeted narrative review began with 15 specified DOIs. J01–J15 preserve that order. The review adds TabPFN (J16), conformal inference (J17) and an earlier interpretability argument (J18). Crossref work records supplied bibliographic fields except for J02 and J18, for which OpenAlex and publication records were used. Journal and publisher pages, indexed abstracts and institutional pages provided additional checks. Publisher issue year takes precedence over online availability. J01 and J04 appeared online in 2025 and belong to 2026 volumes. J02 also appears in a 2026 issue. J14 appears in 2023 despite the older DOI suffix. The complete titles include subtitles omitted from several seed descriptions. Personal honorifics are omitted.

The 42 rows cover 18 journal publications, 14 institutional items and 10 methodological documents. The matrix is the authority for access level.

|Evidence status|Meaning|
|---|---|
|journal_abstract|Abstract text inspected through an index or publisher. No claim of independent replication.|
|journal_abstract_excerpt|Only selected abstract passages, highlights or publisher extracts inspected. Restrict conclusions to those passages.|
|standard_selected|Official standard page or selected provisions consulted. Verify scope and operative version for the reporting date.|
|institution_selected|Selected institutional material. The venue field identifies guidance, reviews, communications or stress exercises. Institutional attribution identifies the issuing body when personal authorship was not established.|
|repository_selected|Selected instructional passages at a pinned snapshot. Year is the commit year. Titles are catalogue locators using exact paths.|
|journal_full_text, working_paper, unverified|Reserved for future complete readings, non-final manuscripts and unresolved records respectively. No current journal entry is claimed as fully read. Keep unverified items out of the BibTeX evidence set until resolved.|

Search concepts included competing exits, mortgage frailty, cure, recovery lag, SICR events, overlays, credit scoring, model shift, explainability and insurance gaps. Selection favoured transferable estimands and explicit failure modes. No exhaustive search, effect pooling, publication-bias correction or full-text quality appraisal was performed. No claim of scientific priority follows. [Working Paper 1](../working_paper_1_draft.md) is an internal synthesis, excluded from the external evidence count.

## Reading a matrix row

Each row has one primary topic and one proposed experiment. Status refers to the nearest **local capability**, not the authors’ implementation. The six statuses are defined in [research gaps](research_gaps.md). Project paths are relative to the repository root. The source URL resolves the public item. A blank DOI means none was verified or needed for that item. For institutional items the dataset field identifies a document rather than an empirical sample. Application columns are the reviewer’s interpretation. For teaching documents the Freddie Mac field records the task to test.

Complexity L means an existing-table check, M a new controlled fit or historical replay and H new linkage, longitudinal reconstruction or substantial simulation. Professional relevance is 1 for indirect context, 2 for a transferable bank workflow and 3 for a direct modelling or validation decision. Academic relevance is 1 for background, 2 for a testable comparison and 3 for a substantive identification, uncertainty or transfer problem. These are ordinal judgements about this project. They are neither journal rankings nor probabilities of success.

For an Australian senior modelling portfolio, produce a short decision memo showing data lineage, sensitivity, materiality, exceptions and who can reject a release. For a doctoral application, accompany the memo with a falsifiable estimand, identification assumptions, simulation design, limitations and results that would overturn the working hypothesis. Never distribute restricted loan records or third-party teaching files.

## Verification trail

Use each DOI link in the matrix to reach the publication. For a metadata refresh, query the DOI through [Crossref](https://api.crossref.org/works/10.1016/j.eswa.2024.123607) or [OpenAlex](https://api.openalex.org/works/https://doi.org/10.1016/j.ejor.2025.10.039) and record discrepancies before changing the year. Specific issue checks include [J01](https://link.springer.com/article/10.1007/s10462-025-11416-2), [J02](https://ideas.repec.org/a/eee/ejores/v331y2026i3p1022-1041.html), [J04](https://link.springer.com/article/10.1007/s10479-025-06546-3), [J07](https://link.springer.com/article/10.1007/s42521-026-00230-2) and [J15](https://www.mdpi.com/1911-8074/19/8/607/notes).

For the partial readings, the accessible passages came from publisher or index records for [J03](https://www.sciencedirect.com/science/article/pii/S095741742400472X), [J05](https://www.sciencedirect.com/science/article/pii/S0169207024000451), [J06](https://www.sciencedirect.com/science/article/pii/S1062976926000128), [J08](https://ideas.repec.org/a/eee/finsta/v73y2024ics157230892400069x.html), [J11](https://www.sciencedirect.com/science/article/abs/pii/S0957417425045567), [J13](https://ideas.repec.org/a/eee/jaecon/v81y2026i3s0165410125000928.html), [J14](https://ideas.repec.org/a/eee/intfor/v39y2023i1p503-518.html) and [J18](https://www.nature.com/articles/s42256-019-0048-x). Before making a replication claim, retrieve the relevant methods and supplementary materials, confirm sample selection, censoring and splitting rules and record a new evidence status. A live page may change or require subscription.

Use the matrix identifiers, rather than a topical match alone, when tracing a decision. For instance, start with J06 for timing, DPOC and DSURV for diagnostics, then examine the local E13 denominator change before specifying R1. When reviewing a publication record, match its author list to the bibliographic key. When reviewing a regulatory item, match its instrument, jurisdiction and effective date to the intended application.
