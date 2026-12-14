/**
 * Retention Conversation Starters Constants
 *
 * Neutral, supportive suggestions framed as constructive dialogue prompts for managers or HR.
 * Never framed as disciplinary actions or performance critiques against the employee.
 * Reviewable by HR leadership.
 */

export interface ConversationStarter {
  category: string;
  topic: string;
  starter: string;
  followUp: string;
}

export const RETENTION_CONVERSATION_STARTERS: Record<string, ConversationStarter[]> = {
  salary_vs_job_level_median: [
    {
      category: "Compensation & Equity",
      topic: "Market Benchmark Review",
      starter:
        "Review current compensation alignment against recent institutional and regional discipline benchmarks for this career level.",
      followUp:
        "Schedule a transparent check-in to discuss the employee's career progression timeline and milestone expectations for advancement.",
    },
    {
      category: "Compensation & Equity",
      topic: "Total Rewards Recognition",
      starter:
        "Explore non-salary institutional opportunities such as conference travel funding, specialized certification stipends, or research allowances.",
      followUp:
        "Clarify how upcoming annual merit and equity review cycles apply to this role grade.",
    },
  ],
  tenure: [
    {
      category: "Early Career Integration",
      topic: "Onboarding & Milestone Check-in",
      starter:
        "Conduct a structured check-in focused on early-career experience: explore role clarity, workload pace, and team integration.",
      followUp:
        "Pair with an experienced peer or cross-department mentor to strengthen institutional community and informal support networks.",
    },
    {
      category: "Early Career Integration",
      topic: "Skill Development Pathways",
      starter:
        "Discuss interest in upcoming high-visibility projects or interdisciplinary working groups that match professional interests.",
      followUp:
        "Ensure regular one-on-one time dedicated to career aspirations rather than purely day-to-day tactical tasks.",
    },
  ],
  promoted_flag: [
    {
      category: "Growth & Advancement",
      topic: "Promotion Criteria & Readiness",
      starter:
        "Walk through documented promotion criteria and competencies together to co-create a clear, step-by-step readiness plan.",
      followUp:
        "Identify stretch opportunities or committee assignments that demonstrate readiness for the next title band.",
    },
    {
      category: "Growth & Advancement",
      topic: "Professional Recognition",
      starter:
        "Acknowledge sustained contributions and discuss opportunities for external leadership, symposium speaking, or curriculum innovation.",
      followUp:
        "Set a dedicated mid-cycle review date specifically to evaluate progression toward promotion benchmarks.",
    },
  ],
  job_level: [
    {
      category: "Role Alignment",
      topic: "Band Mobility & Career Mapping",
      starter:
        "Discuss medium-term trajectory within the department and clarify pathways between technical specialist and leadership tracks.",
      followUp:
        "Provide access to institutional leadership development workshops or executive shadowing sessions.",
    },
  ],
  department: [
    {
      category: "Team Environment",
      topic: "Team Dynamics & Belonging",
      starter:
        "Facilitate open dialogue regarding team workload distribution, meeting culture, and collaboration effectiveness.",
      followUp:
        "Gather anonymous feedback on departmental climate to ensure inclusive practices and psychological safety.",
    },
  ],
  default: [
    {
      category: "General Support",
      topic: "Empathetic Listening Check-in",
      starter:
        "Initiate an open, supportive dialogue: 'What aspects of your current role are most energizing, and where can the institution provide greater support?'",
      followUp:
        "Review flexibility needs, administrative workload balance, and access to campus wellness or professional resources.",
    },
    {
      category: "General Support",
      topic: "Two-way Communication",
      starter:
        "Check whether recent organizational changes or procedural updates have created friction or ambiguity in daily work.",
      followUp:
        "Follow up with written acknowledgment of discussed priorities and concrete institutional commitments.",
    },
  ],
};

/**
 * Returns supportive conversation starters matching an array of factor features.
 */
export function getConversationStartersForFactors(features: string[]): ConversationStarter[] {
  const result: ConversationStarter[] = [];
  const seenTopics = new Set<string>();

  for (const feat of features) {
    const list = RETENTION_CONVERSATION_STARTERS[feat];
    if (list) {
      for (const item of list) {
        if (!seenTopics.has(item.topic)) {
          seenTopics.add(item.topic);
          result.push(item);
        }
      }
    }
  }

  // Fallback to default if none or fewer than 2 found
  if (result.length < 2) {
    for (const item of RETENTION_CONVERSATION_STARTERS.default) {
      if (!seenTopics.has(item.topic)) {
        seenTopics.add(item.topic);
        result.push(item);
      }
    }
  }

  return result.slice(0, 3);
}
