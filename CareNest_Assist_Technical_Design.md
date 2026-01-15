# CareNest Assist -- Technical Design & Build Plan

## Overview

CareNest Assist is an agentic, human-in-the-loop elder care
decision-support system built for the MedGemma Impact Challenge.

------------------------------------------------------------------------

## Phase 1: System Architecture

### Agents

1.  Intent Routing Agent
2.  Clinical Risk Assessment Agent
3.  Mental Health First-Response Agent
4.  Triage & Escalation Agent
5.  Care Plan Summary Agent

------------------------------------------------------------------------

## Inputs from Caregivers

-   Resident demographics
-   Known conditions (optional)
-   Physical observations
-   Mental & behavioral observations
-   Free-text notes
-   Caregiver concern flag

------------------------------------------------------------------------

## Routing Strategy

A lightweight routing layer determines whether inputs require: -
Clinical assessment - Mental health assessment - Or both

Routing is non-diagnostic and explainable.

------------------------------------------------------------------------

## Agent Responsibilities

### Clinical Risk Agent

-   Identifies physical risk signals
-   Flags missing data
-   Outputs risk level (low / moderate / high)

### Mental Health Agent

-   Identifies emotional distress signals
-   Suggests supportive actions
-   Flags escalation triggers

### Triage & Escalation Agent

-   Combines agent outputs
-   Recommends escalation level
-   Defaults to conservative actions

### Care Plan Summary Agent

-   Produces caregiver-friendly checklist
-   Generates handover notes

------------------------------------------------------------------------

## Evaluation Framework

-   Scenario-based testing
-   Safety checks (no diagnosis, no treatment)
-   Escalation correctness
-   Explainability

------------------------------------------------------------------------

## Build Steps

1.  Create repo / notebook structure
2.  Define input/output schemas
3.  Implement routing agent
4.  Implement clinical & mental agents
5.  Implement triage agent
6.  Implement summary agent
7.  Create synthetic scenarios
8.  Run eval harness
9.  Freeze scope

------------------------------------------------------------------------

## Phase 2 (Future)

-   Longitudinal tracking
-   Caregiver learning loop
-   Policy-based escalation tuning
-   Expanded eval framework

------------------------------------------------------------------------

## Safety & Compliance

-   Human-in-the-loop
-   No diagnosis or prescriptions
-   Conservative escalation
-   Transparent reasoning

------------------------------------------------------------------------

## License

CC BY 4.0
