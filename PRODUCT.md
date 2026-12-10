# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Delegated: latest stable Django and Django REST Framework, as required by the assessment.

## Users

Primary user: reviewers evaluating the Backend Django Engineer coding assessment. They need to submit one example journey and inspect route and fuel-stop results.

## Product Purpose

Accept US start and finish locations and return a driving route, fuel stops selected with fuel price and vehicle range in mind, and estimated fuel spend. Assessment success includes a working API and a clear demonstration.

## Operating Context

The project is built for a coding assessment. Reviewers can try the endpoint with Postman or use a small local browser demo to view the route and fuel stops.

## Capabilities and Constraints

- The vehicle achieves 10 miles per gallon and has a maximum range of 500 miles.
- Fuel prices come from the supplied CSV file.
- The route provider should be called once per uncached route when possible.
- The CSV has city, state, and free-form station address fields, but no coordinates; station coordinates need a separate enrichment step before route planning.
- Start and finish must be within the USA.
- The vehicle's initial fuel and station-access distance are not specified in the assessment and must be stated as assumptions in the implementation.

## Evidence on Hand

- The supplied fuel-price assessment CSV in the project root.
- The assessment brief requests an API, code shared on GitHub, and a Loom walkthrough under five minutes. The submission repository is https://github.com/Arnavshukla09/Spotter-Fuel-Planner. No Loom recording is supplied yet.

## Product Principles

- Return results that reviewers can inspect through a simple API request.
- Make fuel-price, range, and initial-fuel assumptions visible.
- Keep external calls few and cache repeatable lookups.
- Preserve the source price observations and do not infer timestamps the data does not contain.
