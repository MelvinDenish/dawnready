# DawnReady: Intelligent Weather & Air-Quality Readiness for Outdoor Events

**Winter Hacks by AWS --- Project Submission**

**Category:** AI for Social Good / Smart Communities / Climate &
Environment

**Tagline:** Don't let the weather decide at the starting line. Know
whether it's safe to start.

The idea has potential, but one important change makes it a stronger
hackathon project:

**Don't position DawnReady as a weather-checking application. Position
it as an outdoor event decision-support system that combines
environmental intelligence, on-ground visual verification, and
actionable safety recommendations.**

Weather apps tell people what the weather is. DawnReady tells event
organizers what to do about it.

------------------------------------------------------------------------

## 1. The Problem

### The 6 AM Problem

Winter mornings in many Indian cities create a particularly difficult
situation for outdoor sports and recreational activities.

College sports fests, running clubs, marathon organizers, trekking
groups and local sports communities often schedule activities between
5:30 AM and 7:00 AM.

Unfortunately, these are also hours when environmental conditions can be
problematic.

Three conditions are particularly important:

1.  **Poor visibility:** Fog and haze can significantly reduce
    visibility on roads, running tracks and trekking trails. This
    creates risks for runners, cyclists, vehicles and groups navigating
    unfamiliar terrain.
2.  **Poor air quality:** Elevated PM2.5 and PM10 concentrations can
    make strenuous outdoor physical activity more concerning,
    particularly for people with asthma or other respiratory
    vulnerabilities.
3.  **Unexpected weather conditions:** Low temperatures, humidity and
    changing weather conditions can affect preparation, hydration and
    physical performance.

### Where Existing Solutions Fall Short

  -----------------------------------------------------------------------
  Existing solution                   Limitation
  ----------------------------------- -----------------------------------
  Weather applications                General weather information, not
                                      event-specific decisions

  AQI applications                    Report pollution but rarely
                                      translate it into activity
                                      recommendations

  Google Maps                         Does not establish whether a trail
                                      or sports ground is safe to use at
                                      dawn

  WhatsApp groups                     Organizers communicate
                                      cancellations manually

  Manual ground inspection            Depends on someone physically
                                      reaching the venue
  -----------------------------------------------------------------------

The biggest gap is not a lack of weather data.

**It is the absence of a unified decision-making system that translates
environmental conditions into clear, timely actions for outdoor event
organizers.**

### A Practical Scenario

Imagine a college organizing an inter-college football tournament at
6:00 AM.

-   5:00 AM: Organizers begin travelling to the venue.
-   5:30 AM: Visibility around the ground is severely reduced.
-   5:45 AM: Participants begin arriving.
-   6:00 AM: Organizers realize that the conditions are unsuitable.

The result is wasted travel, delayed schedules, potential health risks
and poor coordination.

DawnReady aims to identify these problems before participants leave
their homes.

------------------------------------------------------------------------

## 2. The Proposed Solution

**DawnReady** is an AI-powered outdoor activity readiness and
environmental risk assessment platform.

DawnReady collects environmental data, evaluates the conditions at an
event location, optionally verifies actual ground visibility through
photographs, and generates a simple event-readiness recommendation.

Every registered event receives a dynamically updated readiness report.

### Three Possible Event Recommendations

-   **GREEN --- Proceed with precautions:** Conditions meet the
    configured readiness criteria. Follow the recommended preparation
    checklist.
-   **DELAY --- Delay by one hour / reassess:** One or more
    environmental conditions are concerning. Recheck before allowing the
    activity to begin.
-   **STOP --- Do not proceed under current conditions:** Conditions
    cross configured safety limits. Organizers should postpone, relocate
    or cancel the activity.

Avoid treating "mask required" as a universal response. A mask does not
make strenuous exercise safe during severe pollution. The system should
distinguish between general precautions and conditions where
postponement is the safer recommendation.

### The Three Intelligence Layers

**Layer 1 --- Environmental Intelligence**

Collect: - Current and forecast temperature. - AQI and particulate
pollution, especially PM2.5 and PM10. - Humidity. - Wind speed. - Fog
and visibility forecasts, where available. - Precipitation.

**Layer 2 --- On-Ground Verification**

The first person reaching the venue can upload a photograph of the
actual sports ground, road or trail.

The system uses visual analysis to identify whether the actual
conditions differ from the forecast.

For example, the weather API may indicate moderate visibility, but the
ground photograph may reveal dense fog.

**Layer 3 --- Activity-Specific Decision Intelligence**

The system considers: - Type of activity. - Planned starting time. -
Venue conditions. - Expected duration and intensity. - Environmental
risk indicators.

It then produces a recommendation, explanation and checklist tailored to
that activity.

The same environmental conditions should not automatically produce
identical recommendations for a casual walk, a competitive marathon and
a strenuous hill trek.

### Example Readiness Report

*Illustrative assessment --- Chennai --- College football tournament.
These values are mock data, not a live weather assessment.*

  Indicator                    Example value
  ----------------- ------------------------
  Assessment time                   05:30 AM
  Air quality         AQI 185 (illustrative)
  Temperature                           17°C
  Visibility                             Low
  Humidity                               91%
  Recommendation                       DELAY

**Why this recommendation?** - Air pollution is elevated. - Ground
visibility needs further verification. - High-intensity activity should
not begin until conditions are reassessed.

**Recommended actions** 1. Delay the match and reassess in 30 minutes.
2. Ask the ground volunteer to upload a fresh photograph. 3. Keep
participants informed through the event link.

------------------------------------------------------------------------

## 3. How DawnReady Works

The complete user journey:

1.  **Organizer creates an event.** The organizer enters the event name,
    activity, venue location, date, starting time and expected
    intensity.
2.  **DawnReady schedules an environmental assessment.** The system
    creates an automated assessment for 30 minutes before the event. For
    a 6 AM event, this means 5:30 AM.
3.  **AWS Lambda retrieves environmental data.** The application
    collects AQI, temperature, humidity, wind and visibility-related
    information from external data providers.
4.  **Risk engine evaluates the conditions.** A deterministic rules
    engine checks the environmental measurements against
    activity-specific thresholds.
5.  **On-ground verification.** An organizer or designated ground
    volunteer uploads a photograph. The system analyzes the image for
    visual obstructions and image quality.
6.  **AI generates an explanation and checklist.** Amazon Bedrock
    converts the assessment into understandable, activity-specific
    recommendations.
7.  **Participants receive a shareable readiness report.** The organizer
    shares a public event link through WhatsApp. Participants can see
    the current recommendation, its reasoning and the next reassessment
    time.

------------------------------------------------------------------------

## 4. Technical Implementation --- AWS Architecture

A serverless architecture keeps infrastructure requirements and
operational complexity relatively low, which is useful for a four-day
hackathon.

### Architecture Overview

``` mermaid
flowchart TD
    A["Organizer Web App"] --> B["Amazon API Gateway"]
    B --> C["AWS Lambda"]
    C --> D["Amazon DynamoDB"]
    C --> E["EventBridge Scheduler"]
    E --> F["Scheduled Assessment Lambda"]
    F --> G["Weather / AQI APIs"]
    G --> H["Environmental Risk Engine"]
    I["Volunteer Ground Photo"] --> J["Amazon S3"]
    J --> K["Image Analysis Lambda"]
    K --> L["Amazon Rekognition"]
    L --> H
    H --> M["Amazon Bedrock"]
    M --> N["Recommendation Generator"]
    N --> D
    N --> O["WhatsApp Shareable Event Link"]
    A --> P["Public Readiness Dashboard"]
    P --> D
```

### AWS Services and Their Roles

  -----------------------------------------------------------------------
  AWS service                         Purpose
  ----------------------------------- -----------------------------------
  Amazon API Gateway                  Exposes backend APIs to the
                                      frontend

  AWS Lambda                          Executes backend logic and
                                      environmental assessments

  Amazon EventBridge Scheduler        Automatically triggers event
                                      assessments

  Amazon S3                           Stores uploaded ground photographs

  Amazon Rekognition                  Analyzes visual obstructions, scene
                                      labels and image quality

  Amazon Bedrock                      Generates contextual explanations
                                      and preparation checklists

  Amazon DynamoDB                     Stores events, readings,
                                      assessments and recommendations

  Amazon CloudWatch                   Logs execution and monitors
                                      failures
  -----------------------------------------------------------------------

### A. EventBridge Scheduler + Lambda

This is the automation backbone.

When an organizer creates an event, the backend calculates an assessment
time.

Example: - Event starts: 6:00 AM. - Initial assessment: 5:30 AM. -
Reassessment: 6:00 AM if necessary. - Further reassessment: configurable
based on the event's status.

EventBridge Scheduler invokes a Lambda function at the scheduled time.
It supports recurring and one-time schedules, including configurable
time zones.

**Implementation:** 1. Organizer submits event information. 2. API
Gateway forwards it to the event-creation Lambda. 3. Lambda stores the
event in DynamoDB. 4. Lambda creates a one-time EventBridge Scheduler
schedule. 5. At the scheduled time, EventBridge invokes the assessment
Lambda. 6. The assessment Lambda fetches environmental information and
updates the event status.

Use the `Asia/Kolkata` time zone for Indian events instead of hardcoding
UTC offsets.

### B. Environmental Data Collection

DawnReady should collect:

  Parameter           Why it matters
  ------------------- ----------------------------------------------------
  AQI                 Indicates ambient pollution
  PM2.5 / PM10        Identifies particulate pollution
  Temperature         Helps tailor preparation
  Relative humidity   Provides additional weather context
  Wind speed          Helps understand dispersion and outdoor conditions
  Visibility          Indicates potential fog-related hazards
  Precipitation       Helps identify wet or slippery conditions

Potential data sources: - IMD API Management Portal:
https://api.imd.gov.in/public/ - CPCB Air Quality Portal:
https://airquality.cpcb.gov.in/ - Open-Meteo: https://open-meteo.com/

Do not assume that every source provides hyper-local, real-time
visibility or PM2.5 data for every location. Build a source-availability
and freshness check. If a reading is stale or unavailable, the system
must explicitly report uncertainty instead of treating missing data as
safe.

### C. Amazon S3 + Rekognition: Ground Truth Verification

Forecasts and nearby weather stations do not necessarily represent
conditions at the actual event venue.

A photograph from the ground can provide an additional observation.

**Proposed workflow:** 1. Volunteer opens the event link. 2. Takes a
photograph from a designated observation point. 3. Photograph is
uploaded to an S3 bucket using a presigned URL. 4. S3 triggers a Lambda
function. 5. Lambda invokes Amazon Rekognition's `DetectLabels` API with
`IMAGE_PROPERTIES`. 6. The application evaluates scene labels and
image-quality information. 7. The result is combined with the
environmental readings.

Rekognition can provide image labels and brightness, sharpness and
contrast measurements.

**Technical limitation:** Rekognition does not directly calculate
meteorological visibility in meters.

Low image contrast can result from fog, but also from poor lighting,
camera quality, exposure and other conditions.

A more defensible implementation: - Establish fixed reference markers at
the venue, such as cones or signboards at known distances. - Ask
volunteers to capture images from a consistent observation point. - Use
image processing to determine whether those markers are visible. - Use
Rekognition for image-quality and scene information. - Return a
visibility confidence classification: clear, reduced, severely obscured
or inconclusive.

For the MVP, a fixed reference-marker test with basic computer vision is
more defensible than asking a general AI model to guess visibility from
a random photograph.

### D. Amazon Bedrock: Contextual Recommendation Engine

Bedrock should not decide whether an event is safe.

The actual risk assessment should be performed using transparent,
deterministic rules. Bedrock should explain those results and generate
useful preparation instructions.

This separation matters because generative AI can hallucinate, and
safety recommendations need traceable reasoning.

**Input to Bedrock:**

``` json
{
  "activity": "football",
  "intensity": "high",
  "temperature_c": 17,
  "aqi": 185,
  "pm25": 92,
  "visibility_status": "reduced",
  "risk_flags": [
    "elevated_air_pollution",
    "reduced_visibility"
  ],
  "decision": "DELAY"
}
```

**Expected Bedrock output:**

``` json
{
  "summary": "Delay the football match and reassess conditions.",
  "reasons": [
    "Elevated particulate pollution",
    "Reduced ground visibility"
  ],
  "checklist": [
    "Inform participants about the delay",
    "Reassess ground visibility",
    "Avoid intense warm-up until conditions improve"
  ],
  "next_check_minutes": 30
}
```

Use a Bedrock model with structured output support where available,
validate its response against a JSON schema, and reject any generated
recommendation that conflicts with the rules engine's decision.

Bedrock can tailor non-medical warm-up suggestions to the activity and
weather. It should not prescribe breathing exercises as a way to
overcome poor air quality.

------------------------------------------------------------------------

## 5. The Risk Assessment Engine

This is what separates DawnReady from an AI chatbot connected to a
weather API.

The decision engine should use transparent rules and multiple
independent risk dimensions.

### Proposed Assessment Dimensions

  Dimension          Assessment
  ------------------ ---------------------------------------------------------
  Air quality        Pollution category and pollutant concentrations
  Visibility         Measured or estimated visibility and image verification
  Weather            Temperature, humidity, wind and rainfall
  Activity           Intensity, duration and type
  Data reliability   Reading age, source and confidence

### Illustrative Decision-Making Logic

``` python
def assess_event(event, environment, ground):
    reasons = []

    # Data availability and freshness
    if not environment.is_fresh:
        return "REASSESS", ["Environmental data unavailable or stale"]

    # Serious visibility hazard
    if ground.visibility == "severely_obscured":
        return "STOP", ["Severely reduced ground visibility"]

    # Air quality risk
    if environment.aqi_category in ["Severe"]:
        return "STOP", ["Severe air pollution"]

    if environment.aqi_category == "Very Poor":
        if event.intensity == "high":
            return "STOP", ["Very poor air quality for high-intensity activity"]

    # Other environmental risk flags
    if ground.visibility == "reduced":
        reasons.append("Reduced ground visibility")

    if environment.aqi_category in ["Poor", "Very Poor"]:
        reasons.append("Elevated air pollution")

    if environment.rain_risk == "high":
        reasons.append("Potentially unsafe ground conditions")

    if reasons:
        return "DELAY", reasons

    return "GREEN", ["No configured critical risk detected"]
```

This is illustrative pseudocode, not a medically validated safety
algorithm.

### Important Considerations

-   Use the official CPCB AQI categories as the pollution classification
    baseline. India's National AQI has six categories from Good to
    Severe.
-   AQI values should not be treated as precise instantaneous exposure
    measurements. Record the measurement timestamp and averaging period.
-   A poor-quality photograph must produce an inconclusive result, not a
    false green status.
-   A missing visibility reading must never be interpreted as good
    visibility.
-   A green status means that no configured critical risk was detected.
    It is not a guarantee of safety.
-   Allow organizers to configure event-specific operating rules, but do
    not allow them to override critical safety warnings silently.

Every recommendation should include its reasoning and data sources.
Organizers should be able to answer why an event was delayed.

------------------------------------------------------------------------

## 6. Features That Would Make DawnReady Stand Out

I would divide the product into three functional modules.

### 1. Event Readiness Dashboard

-   Create and manage events.
-   Select sports, trekking or running.
-   View environmental readings.
-   Track readiness status.
-   View historical assessments.

### 2. GroundCheck

-   Volunteer photograph uploads.
-   On-ground visibility verification.
-   Image quality checks.
-   Timestamped observations.
-   Confidence and uncertainty reporting.

### 3. Smart Event Advisory

-   Activity-specific preparation checklists.
-   Automated reassessment.
-   Shareable event links.
-   Delay and cancellation announcements.
-   Participant-facing notifications.

### Additional Feature: Crowd Confirmation

Suppose the ground volunteer uploads a photograph, but the conditions
change rapidly.

Participants and organizers can submit quick observations: - Visibility
is improving. - Visibility is worsening. - Rain has started. - Ground is
slippery.

These reports should be treated as supplementary signals, not
substitutes for environmental measurements or professional safety
assessments.

### Event-Specific Readiness Profiles

  -----------------------------------------------------------------------
  Activity                            Important considerations
  ----------------------------------- -----------------------------------
  Marathon                            Prolonged exertion, roadside
                                      visibility, air pollution

  Football                            High-intensity activity, ground
                                      visibility, surface condition

  Gully cricket                       Ball visibility, lighting, local
                                      ground conditions

  Hill trekking                       Trail visibility, rainfall, wind,
                                      temperature

  Cycling                             Road visibility, traffic
                                      interaction, air quality
  -----------------------------------------------------------------------

This makes DawnReady a reusable platform rather than a single-purpose
AQI dashboard.

------------------------------------------------------------------------

## 7. Implementation Stack

  Component        Technology
  ---------------- ------------------------------
  Frontend         React + Vite
  Styling          Tailwind CSS
  Backend          Python + AWS Lambda
  API layer        Amazon API Gateway
  Database         Amazon DynamoDB
  Scheduling       Amazon EventBridge Scheduler
  Image storage    Amazon S3
  Image analysis   Amazon Rekognition + OpenCV
  Generative AI    Amazon Bedrock
  Hosting          AWS Amplify
  Monitoring       Amazon CloudWatch

### Suggested Database Design

**Events table**

``` json
{
  "event_id": "EVT001",
  "organizer_id": "ORG001",
  "event_name": "Intercollege Football",
  "activity": "football",
  "intensity": "high",
  "location": {
    "latitude": 13.08,
    "longitude": 80.27
  },
  "event_time": "2026-12-19T06:00:00+05:30",
  "status": "DELAY",
  "next_assessment": "2026-12-19T06:00:00+05:30"
}
```

**Assessments table**

``` json
{
  "assessment_id": "ASMT001",
  "event_id": "EVT001",
  "timestamp": "2026-12-19T05:30:00+05:30",
  "aqi": 185,
  "temperature": 17,
  "humidity": 91,
  "visibility_status": "reduced",
  "decision": "DELAY",
  "reasons": [
    "Elevated air pollution",
    "Reduced visibility"
  ],
  "confidence": "medium"
}
```

**Ground observations table**

Stores image references, uploader role, upload time, image quality,
detection results and verification status.

Keep assessments as historical records instead of overwriting them. This
allows organizers to see how conditions evolved and why the status
changed.

### API Endpoints

  Method   Endpoint                     Purpose
  -------- ---------------------------- -----------------------------
  POST     `/events`                    Create event
  GET      `/events/{id}`               Get event details
  GET      `/events/{id}/readiness`     Get current assessment
  POST     `/events/{id}/groundcheck`   Upload ground observation
  GET      `/events/{id}/history`       View previous assessments
  POST     `/events/{id}/reassess`      Trigger manual reassessment

------------------------------------------------------------------------

## 8. What Should Be Built During Winter Hacks?

With four days available, prioritize a working end-to-end experience
over a large collection of incomplete features.

### P0 --- Must Work (Core MVP)

-   Organizer creates an event.
-   Location and activity are configurable.
-   Real environmental API integration.
-   EventBridge triggers scheduled Lambda assessment.
-   Rule engine generates readiness status.
-   Bedrock generates contextual explanations.
-   Public shareable event dashboard.
-   S3 photo upload and basic ground verification.

### P1 --- Strong Differentiators

-   Rekognition image-quality analysis.
-   Fixed-distance reference-marker verification.
-   Automated reassessment.
-   Activity-specific checklists.
-   Assessment history.

### P2 --- Future Extensions

-   WhatsApp Business API integration.
-   Crowd-sourced observations.
-   Multiple venue comparisons.
-   Route-level trekking assessments.
-   Historical environmental risk analysis.

Do not spend the weekend integrating WhatsApp Business API unless the
core product is already working. A public shareable URL with a WhatsApp
share action is sufficient to demonstrate the communication workflow.

### Four-Day Execution Plan

**Day 1 --- December 17: Foundation** - React frontend and event
creation. - AWS account and IAM configuration. - API Gateway, Lambda and
DynamoDB. - Integrate weather and AQI sources. - Get one environmental
assessment working.

**Day 2 --- December 18: Intelligence** - Implement deterministic risk
engine. - Integrate Amazon Bedrock. - Create readiness dashboard. -
Configure EventBridge Scheduler. - Demonstrate automated assessment.

**Day 3 --- December 19: GroundCheck** - Implement S3 image uploads. -
Integrate Rekognition. - Implement reference-marker verification. - Add
historical assessments. - Test multiple environmental scenarios.

**Day 4 --- December 20: Submission** - Fix critical bugs. - Deploy
frontend and backend. - Record the three-minute demo. - Finalize README
and architecture diagram. - Submit before midnight IST.

------------------------------------------------------------------------

## 9. Submission-Ready Project Description

# DawnReady --- Intelligent Outdoor Event Readiness Platform

**Tagline:** Don't let the weather decide at the starting line.

### Problem Statement

Winter mornings in India are a popular time for outdoor activities,
including college sports tournaments, marathons, cycling events and hill
treks. However, these activities frequently begin during hours when fog,
haze, poor visibility and elevated air pollution can create hazardous
conditions.

Event organizers typically depend on separate weather and AQI
applications, manual ground inspections and WhatsApp communication to
make last-minute decisions. These sources provide environmental
information but do not translate it into actionable, activity-specific
event recommendations.

Consequently, participants may travel to unsuitable venues, events may
be delayed without adequate notice, and individuals may engage in
strenuous physical activity under unfavorable environmental conditions.

### Proposed Solution

DawnReady is an AI-powered environmental intelligence and outdoor event
readiness platform that helps organizers make informed decisions before
outdoor activities begin.

It combines hyper-local environmental information, automated risk
assessment and on-ground visual verification to generate an
understandable readiness recommendation.

Organizers can register an event by specifying its location, activity
type, intensity and starting time. DawnReady automatically schedules an
environmental assessment before the event and generates one of three
recommendations:

-   **GREEN:** Proceed, subject to routine precautions.
-   **DELAY:** Postpone temporarily and reassess conditions.
-   **STOP:** Do not proceed under the current conditions.

Participants receive a shareable event readiness page containing the
latest status, environmental readings, reasons behind the recommendation
and preparation checklist.

### Key Features

1.  **Environmental Intelligence:** Collects air-quality, particulate
    pollution, temperature, humidity, wind and visibility-related
    information from external data providers.
2.  **GroundCheck --- Visual Verification:** Allows designated
    volunteers to upload photographs of the actual event venue. Amazon
    S3 and Amazon Rekognition support image storage, scene analysis and
    image-quality assessment, while reference-marker-based computer
    vision helps evaluate actual visibility.
3.  **Automated Risk Assessment:** Uses a transparent, activity-specific
    rules engine to evaluate environmental conditions and determine
    event readiness.
4.  **AI-Powered Event Advisory:** Uses Amazon Bedrock to generate
    contextual explanations, preparation checklists and recommendations
    based on the assessment.
5.  **Automated Event Monitoring:** Schedules environmental
    reassessments before and, when necessary, during events.
6.  **Shareable Readiness Reports:** Provides organizers with a public
    event link that can be distributed through WhatsApp and other
    communication channels.

### AWS Architecture

-   **Amazon EventBridge Scheduler:** Automatically triggers
    environmental assessments before registered events.
-   **AWS Lambda:** Executes environmental data collection, risk
    assessment and backend operations.
-   **Amazon API Gateway:** Connects the frontend with backend services.
-   **Amazon DynamoDB:** Stores event information, environmental
    readings and assessment history.
-   **Amazon S3:** Stores ground photographs.
-   **Amazon Rekognition:** Analyzes uploaded photographs for image
    quality and scene information.
-   **Amazon Bedrock:** Generates contextual event advisories and
    activity-specific checklists.
-   **Amazon CloudWatch:** Provides application logging and monitoring.

### Target Users

-   College sports fest organizers.
-   Marathon and running clubs.
-   Trekking and cycling communities.
-   Schools and outdoor activity coordinators.
-   Local sports associations.
-   Event management organizations.

### Impact

DawnReady aims to shift outdoor event planning from reactive
cancellation to proactive environmental decision-making.

By combining environmental data with on-ground observations and
automated communication, it can help organizers identify potentially
unsuitable conditions earlier, reduce unnecessary travel, improve
participant awareness and support more informed outdoor activity
decisions.

**DawnReady doesn't just tell you what the weather is. It helps you
decide whether your event should begin.**

------------------------------------------------------------------------

## 10. Three-Minute Demonstration Video

The recorded demonstration is especially important. Winter Hacks judges
the recorded demonstration, not a live presentation.

Structure the video around one complete scenario.

### Demo Storyboard --- 2 minutes 50 seconds

**0:00--0:25 --- Introduce the problem**

Show a foggy sports ground and explain the 6 AM problem.

Suggested narration: "Thousands of outdoor activities begin early in the
morning. But organizers often discover poor visibility and pollution
only after participants arrive."

**0:25--0:55 --- Create an event**

Demonstrate creating a football tournament at a specific location,
scheduled for 6 AM.

**0:55--1:25 --- Automated assessment**

Show actual environmental API readings and the EventBridge-triggered
Lambda execution. Demonstrate the risk engine producing its decision.

**1:25--1:55 --- GroundCheck**

Upload a photograph of a foggy ground. Show the S3 upload, Rekognition
analysis and reference-marker verification.

**1:55--2:25 --- Bedrock advisory**

Show the generated explanation and tailored checklist. Make clear that
Bedrock explains the rules-engine decision.

**2:25--2:50 --- Participant experience**

Open the public readiness link and demonstrate how an organizer can
share it through WhatsApp.

**Critical:** Show the actual AWS services working. For example, show an
EventBridge execution invoking Lambda, an S3 upload triggering image
processing, and a Bedrock response appearing in the application. The
judges need to see the AWS implementation, not just AWS logos in an
architecture diagram.

------------------------------------------------------------------------

## 11. How to Improve the Competitiveness of the Idea

  -----------------------------------------------------------------------
  Original approach                   Stronger approach
  ----------------------------------- -----------------------------------
  Weather + AQI checker               Event-specific readiness assessment

  Green / Delay / Mask Required       Green / Delay / Stop

  Random photograph analysis          Fixed-reference ground verification

  Bedrock decides safety              Deterministic safety engine +
                                      Bedrock explanation

  Generic warm-up tips                Activity-specific recommendations

  WhatsApp notification               Shareable live event readiness page

  One-time 5:30 AM check              Automated reassessment and status
                                      history
  -----------------------------------------------------------------------

### Three Things That Can Differentiate the Project

**1. Forecast Versus Ground Reality**

Weather services provide information about a location or nearby
monitoring station. DawnReady supplements this with actual observations
from the event venue.

You are combining two types of intelligence: - Environmental
intelligence from external data sources. - Physical ground observations
from the people present at the venue.

**2. Activity-Aware Recommendations**

A marathon, a football tournament and a hill trek have different
operational requirements. The platform should understand these
differences instead of displaying the same AQI warning to everyone.

**3. Automated Decision Communication**

The system should not stop after generating a recommendation. It should
help organizers communicate that recommendation to every participant
through a persistent event page, reassess conditions and publish status
changes.

------------------------------------------------------------------------

## 12. What to Be Careful About

  -----------------------------------------------------------------------
  Potential criticism                 How to address it
  ----------------------------------- -----------------------------------
  Why not use an existing weather     Demonstrate event-specific
  app?                                decisions, ground verification and
                                      automated communication.

  Can Rekognition measure visibility? No. Use image-quality analysis
                                      alongside fixed-distance
                                      reference-marker computer vision.

  Can Bedrock decide whether exercise No. Keep safety decisions in a
  is safe?                            transparent rules engine.

  Is the AQI hyper-local?             Display the monitoring station,
                                      distance, timestamp and data
                                      freshness.

  Does a mask make pollution safe for No. Avoid this recommendation for
  exercise?                           strenuous activity.

  What if the API is unavailable?     Return an uncertain/reassessment
                                      status rather than GREEN.

  Can a single photo represent the    Treat it as one observation with a
  entire venue?                       confidence level, not definitive
                                      proof.
  -----------------------------------------------------------------------

The health aspect deserves particular care. WHO notes that air pollution
increases pollutant inhalation during physical activity and that
recommendations should account for susceptible populations and
environmental conditions.

DawnReady should be presented as a decision-support tool, not a medical
device or a guarantee of safety.

------------------------------------------------------------------------

## 13. Winter Hacks Submission Strategy

**Event:** Winter Hacks 2026\
**Organizer:** AWS Builder Center × WeMakeDevs\
**Submission deadline:** 20 December, midnight IST

Submission requirements: - Project must be newly built during the
hackathon. - Team size: 1--4 eligible university students. - AWS usage
is mandatory and must be demonstrated. - Public GitHub repository
required. - YouTube demo video must be under three minutes. - Short
project write-up required. - Student verification through AWS Builder
Center is mandatory.

The five judging dimensions are: 1. Idea and impact. 2. Built on AWS. 3.
Design and usability. 4. Execution. 5. Demo video.

### Recommended Prioritization

Suggested allocation of development effort (not official judging
weights):

  Area                       Effort
  ------------------------ --------
  Working core workflow         35%
  Ground verification           25%
  AWS integration               20%
  UI and usability              12%
  Demo and documentation         8%

Do not try to build a full commercial-grade weather intelligence
platform in four days. A working demonstration using one or two
locations, a few activity types and a small set of well-tested risk
rules is more valuable.

------------------------------------------------------------------------

## 14. Final Verdict

**Worth building.**

Retain DawnReady as the project.

Its strongest technical feature is not Bedrock, and it isn't the weather
API. It is the combination of **automated environmental assessment +
on-ground visual verification + activity-aware decision support**.

That gives the project a clear problem, a demonstrable AWS architecture,
a meaningful AI component and an understandable end user.

Build the first demonstration around a college sports tournament, not
all five activity categories. Once the workflow works for football, show
how the activity profile can be switched to marathon or trekking.

That will make the product easier to understand and the implementation
easier to finish.

### Useful References

-   AWS --- Scheduling Lambda with EventBridge Scheduler:
    https://docs.aws.amazon.com/scheduler/latest/UserGuide/managing-schedule.html
-   AWS --- Rekognition image properties:
    https://docs.aws.amazon.com/rekognition/latest/dg/image-quality.html
-   AWS --- Amazon Bedrock:
    https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html
-   India Meteorological Department API portal:
    https://api.imd.gov.in/public/
-   CPCB --- National AQI framework: https://airquality.cpcb.gov.in/

------------------------------------------------------------------------

**Recommended next step:** Convert this proposal into a build-ready PRD
with exact Lambda functions, DynamoDB schemas, API contracts, AWS
architecture and a prioritized task breakdown for the team.
