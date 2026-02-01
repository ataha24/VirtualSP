# VirtualSP

> **When Patients Remember**: Enforcing Interpersonal Consequences in LLM-Based Clinical Simulations

Welcome to the documentation for **VirtualSP**. This project implements a neurology-focused standardized patient (SP) simulation that moves beyond simple prompt engineering by introducing **explicit state control**.

## Key Concepts

The core innovation is separating the patient's **knowledge** from their **willingness to disclose it**.

### 1. Explicit State Tracking
We maintain a persistent state vector for the patient that includes:
- **Trust**: (0.0 - 1.0) How much the patient trusts the clinician.
- **Frustration**: (0.0 - 1.0) How annoyed the patient is.
- **Fatigue**: (0.0 - 1.0) How tired the patient is.

### 2. Deterministic Behavior
Patient behavior is not left to the whims of the LLM. It is controlled by a state machine:
- **High Trust**: Full disclosure, clear answers.
- **Low Trust**: Vague answers, withholding information.
- **Critical Failure**: Patient asks to stop the interview.

## Architecture

```mermaid
graph LR
    A[Trainee] -->|Chat| B(Classifier);
    B -->|Intent| C{State Machine};
    C -->|Update State| D[Patient State];
    D -->|Context| E[Response Generator];
    E -->|Reply| A;
```

## Getting Started

- Check out the [Setup Guide](setup.md) to run the simulation locally.
- Read the [Contributing Guide](contributing.md) to help develop the project.
- Explore the [API Reference](api/endpoints.md) for technical details.
