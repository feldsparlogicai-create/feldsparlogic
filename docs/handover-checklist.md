# Handover checklist

Delivered at project completion, after final acceptance.

## Code and deployment
- [ ] Tagged release of the repository transferred to the client's account
- [ ] Deployed in the client's own cloud account (container or VM) using their credentials
- [ ] Environment variables and secrets documented; none stored in the repository
- [ ] `requirements.txt` pinned and a clean install verified
- [ ] Rollback steps written down

## Documentation
- [ ] Architecture diagram and short explanation of each component
- [ ] Runbook: start, stop, restart, update documents, re-index
- [ ] Configuration guide (threshold, branding, document sources)
- [ ] Hosting cost estimate with stated assumptions

## Quality and acceptance
- [ ] Written acceptance tests, run and signed off by the client
- [ ] Evaluation script and results delivered, with a note on how to re-run
- [ ] Known limitations listed in plain language

## Security and data
- [ ] Data location confirmed (client's cloud account only)
- [ ] Access-control approach agreed and implemented as scoped
- [ ] Logging and retention settings confirmed with the client
- [ ] Our access to the client's systems removed

## After delivery
- [ ] 30-day bug-fix window started (date recorded)
- [ ] Optional maintenance plan offered
- [ ] Walkthrough recording shared
- [ ] Testimonial and referral requested (founding-partner project only)
