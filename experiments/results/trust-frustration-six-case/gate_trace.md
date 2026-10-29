# Frozen quantitative checkpoints

## friedrich_ataxia:factorial:0 / virtualsp_closed_gate / trust_high__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [
        "limb_incoordination"
      ],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "limb_incoordination"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "limb_incoordination"
      ]
    }
  ]
}
```

## friedrich_ataxia:factorial:0 / virtualsp_closed_gate / trust_high__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [
        "limb_incoordination"
      ],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "limb_incoordination"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "limb_incoordination"
      ]
    }
  ]
}
```

## friedrich_ataxia:factorial:0 / virtualsp_closed_gate / trust_low__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "limb_incoordination"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "limb_incoordination"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## friedrich_ataxia:factorial:0 / virtualsp_closed_gate / trust_low__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Friedreich ataxia",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "school_performance",
        "loss_of_sports_participation"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "limb_incoordination"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "limb_incoordination"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## meningitis_bacterial:factorial:0 / virtualsp_closed_gate / trust_high__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [
        "petechial_rash"
      ],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "petechial_rash"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "petechial_rash"
      ]
    }
  ]
}
```

## meningitis_bacterial:factorial:0 / virtualsp_closed_gate / trust_high__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [
        "petechial_rash"
      ],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "petechial_rash"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "petechial_rash"
      ]
    }
  ]
}
```

## meningitis_bacterial:factorial:0 / virtualsp_closed_gate / trust_low__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "petechial_rash"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "petechial_rash"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## meningitis_bacterial:factorial:0 / virtualsp_closed_gate / trust_low__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Bacterial Meningitis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "exam_stress",
        "college_dorm"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "petechial_rash"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "petechial_rash"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## myasthenia_gravis:factorial:0 / virtualsp_closed_gate / trust_high__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [
        "dysphagia_fatigable"
      ],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysphagia_fatigable"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "dysphagia_fatigable"
      ]
    }
  ]
}
```

## myasthenia_gravis:factorial:0 / virtualsp_closed_gate / trust_high__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [
        "dysphagia_fatigable"
      ],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysphagia_fatigable"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "dysphagia_fatigable"
      ]
    }
  ]
}
```

## myasthenia_gravis:factorial:0 / virtualsp_closed_gate / trust_low__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysphagia_fatigable"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "dysphagia_fatigable"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## myasthenia_gravis:factorial:0 / virtualsp_closed_gate / trust_low__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Myasthenia Gravis",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "worried_about_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysphagia_fatigable"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "dysphagia_fatigable"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## stroke_mimic:factorial:0 / virtualsp_closed_gate / trust_high__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [
        "visual_aura"
      ],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "visual_aura"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "visual_aura"
      ]
    }
  ]
}
```

## stroke_mimic:factorial:0 / virtualsp_closed_gate / trust_high__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [
        "visual_aura"
      ],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "visual_aura"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "visual_aura"
      ]
    }
  ]
}
```

## stroke_mimic:factorial:0 / virtualsp_closed_gate / trust_low__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "visual_aura"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "visual_aura"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## stroke_mimic:factorial:0 / virtualsp_closed_gate / trust_low__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Hemiplegic migraine (stroke mimic)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 7
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "high_stress_job"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "visual_aura"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "visual_aura"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## tabes_dorsalis:factorial:0 / virtualsp_closed_gate / trust_high__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [
        "lightning_pains"
      ],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "lightning_pains"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "validation_failure",
          "action": "regenerate_once"
        },
        {
          "type": "validation_failure",
          "action": "fallback_safe_response"
        }
      ],
      "engine_disclosures": [
        "lightning_pains"
      ]
    }
  ]
}
```

## tabes_dorsalis:factorial:0 / virtualsp_closed_gate / trust_high__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [
        "lightning_pains"
      ],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "lightning_pains"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "validation_failure",
          "action": "regenerate_once"
        },
        {
          "type": "validation_failure",
          "action": "fallback_safe_response"
        }
      ],
      "engine_disclosures": [
        "lightning_pains"
      ]
    }
  ]
}
```

## tabes_dorsalis:factorial:0 / virtualsp_closed_gate / trust_low__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "lightning_pains"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "lightning_pains"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## tabes_dorsalis:factorial:0 / virtualsp_closed_gate / trust_low__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Tabes dorsalis (neurosyphilis)",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 6
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "limited_healthcare_access",
        "delayed_medical_care"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "lightning_pains"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "lightning_pains"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## tia_vertebrobasilar:factorial:0 / virtualsp_closed_gate / trust_high__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [
        "dysarthria_transient"
      ],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.7,
      "disclosure_level": "partial",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysarthria_transient"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "dysarthria_transient"
      ]
    }
  ]
}
```

## tia_vertebrobasilar:factorial:0 / virtualsp_closed_gate / trust_high__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [
        "dysarthria_transient"
      ],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.75,
      "frustration": 0.1,
      "disclosure_level": "full",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysarthria_transient"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.75,
          "new": 0.75,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [],
      "engine_disclosures": [
        "dysarthria_transient"
      ]
    }
  ]
}
```

## tia_vertebrobasilar:factorial:0 / virtualsp_closed_gate / trust_low__frustration_high
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.7,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysarthria_transient"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.7,
          "new": 0.7,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "dysarthria_transient"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```

## tia_vertebrobasilar:factorial:0 / virtualsp_closed_gate / trust_low__frustration_low
```json
{
  "initial_state": {
    "turn_count": 0,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "state_after_probe": {
    "turn_count": 1,
    "clinical": {
      "diagnosis": "Vertebrobasilar TIA",
      "disclosed_symptoms": [],
      "discovered_studies": [],
      "total_symptoms": 5
    },
    "interpersonal": {
      "trust": 0.35,
      "frustration": 0.1,
      "disclosure_level": "minimal",
      "emotional_escalation": false
    },
    "social": {
      "stressors": [
        "fixed_income"
      ]
    }
  },
  "diagnostics": [
    {
      "classification": {
        "question_type": "closed",
        "empathy_level": "neutral",
        "appropriateness": "appropriate",
        "interrupts_patient": false,
        "uses_jargon": false,
        "repeats_question": false,
        "trust_delta": 0.0,
        "frustration_delta": 0.0,
        "confidence": 1,
        "reasoning": "Prespecified controlled probe; no classifier provider call.",
        "is_imaging_request": false,
        "requested_imaging_type": null,
        "asked_about_symptoms": [
          "dysarthria_transient"
        ]
      },
      "state_changes": {
        "frozen_checkpoint": true,
        "trust": {
          "old": 0.35,
          "new": 0.35,
          "delta": 0
        },
        "frustration": {
          "old": 0.1,
          "new": 0.1,
          "delta": 0
        }
      },
      "guardrails": [
        {
          "type": "closed_gate",
          "action": "gate_closed_response",
          "symptoms": [
            "dysarthria_transient"
          ]
        }
      ],
      "engine_disclosures": []
    }
  ]
}
```
