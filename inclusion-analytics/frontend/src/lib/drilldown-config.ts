import { MetricDefinitionConfig, MetricParam } from "@/types/drilldown";

export const METRIC_CONFIGS: Record<MetricParam, MetricDefinitionConfig> = {
  representation: {
    id: "representation",
    metricType: "representation",
    title: "Representation Ratio",
    shortTitle: "Representation",
    unit: "ratio",
    parityBenchmark: 1.0,
    parityLabel: "1.00 Exact Parity",
    summarySentence:
      "Evaluates whether a demographic group is proportionally represented within an academic or administrative unit relative to their institutional share.",
    definition:
      "The Representation Ratio divides a group's share of an organisational unit (e.g. department or rank) by their share across the entire institution. 1.00 reflects exact demographic parity.",
    interpretation: {
      parity:
        "1.00 indicates the group's proportion in this unit exactly matches their institutional share.",
      favorable:
        "Above 1.00 indicates the group is more concentrated in this unit than across the institution.",
      unfavorable:
        "Below 1.00 indicates under-representation. A ratio of 0.60 reflects a 40% representation deficit.",
    },
    workedExample: {
      context:
        "Demo University has 1,000 employees total, of whom 200 identify as Hispanic (20.0% institutional share).",
      cohortA:
        "In the Engineering Department (100 total employees), 10 individuals are Hispanic (10.0% department share).",
      cohortB: "Institutional Hispanic baseline: 200 / 1000 = 20.0%.",
      calculation: "Representation Ratio = (10 / 100) / (200 / 1000) = 0.10 / 0.20 = 0.50",
      result: "0.50 Ratio",
      interpretation:
        "Hispanic staff in Engineering have a ratio of 0.50, meaning Engineering has half the Hispanic representation found across the wider university.",
    },
  },
  "promotion-gap": {
    id: "promotion-gap",
    metricType: "promotion_gap",
    title: "Promotion Gap",
    shortTitle: "Promotion Gap",
    unit: "% pts",
    parityBenchmark: 0.0,
    parityLabel: "0.0% pts Parity",
    summarySentence:
      "Measures disparity in upward mobility by comparing promotion rates between focus groups and peer reference cohorts.",
    definition:
      "Promotion gap is calculated as the promotion rate of a focus group minus the promotion rate of the reference group (all other employees in that unit combined), expressed in percentage points.",
    interpretation: {
      parity: "0.0 percentage points represents equal promotion velocity across cohorts.",
      favorable: "Positive values indicate the group advanced at a higher rate than peers.",
      unfavorable:
        "Negative values highlight an advancement deficit (e.g. -8.0 pts indicates an 8 percentage point lower promotion rate).",
    },
    workedExample: {
      context:
        "In the School of Business, 50 employees underwent promotional review cycles during the evaluation timeframe.",
      cohortA: "Female faculty: Headcount = 20, promoted = 2. Promotion rate = 2 / 20 = 10.0%.",
      cohortB:
        "Reference group (all other faculty): Headcount = 30, promoted = 9. Promotion rate = 9 / 30 = 30.0%.",
      calculation: "Promotion Gap = 10.0% - 30.0% = -20.0 percentage points",
      result: "-20.0 pts Gap",
      interpretation:
        "Female faculty in Business experienced a promotion velocity deficit of 20 percentage points relative to male and non-binary peers.",
    },
  },
  "pay-gap": {
    id: "pay-gap",
    metricType: "pay_gap",
    title: "Pay Gap Disparity",
    shortTitle: "Pay Disparity",
    unit: "%",
    parityBenchmark: 0.0,
    parityLabel: "0.0% Parity",
    summarySentence:
      "Evaluates percentage differences in median compensation between focus demographics and reference benchmarks, both department-wide and controlled within job levels.",
    definition:
      "Pay gap calculates the percentage difference between the median compensation of the reference group and the median pay of the focus demographic group. Medians protect against distortion from executive outliers.",
    interpretation: {
      parity: "0.0% represents identical median compensation between cohorts.",
      favorable:
        "Values close to 0% reflect equitable compensation. Negative gaps mean the group has higher median pay.",
      unfavorable:
        "Positive values indicate lower pay for the focus group (e.g. 9.3% indicates 90.7 cents on the dollar).",
    },
    workedExample: {
      context: "Evaluating compensation within the Associate Professor rank across STEM faculties.",
      cohortA: "Focus group median salary = $88,000.",
      cohortB: "Reference peer group median salary = $98,000.",
      calculation: "Pay Gap = ($98,000 - $88,000) / $98,000 = $10,000 / $98,000 = 10.2%",
      result: "10.2% Pay Gap",
      interpretation:
        "Controlled for rank and tenure, the focus group receives 10.2% less in median base salary than peer colleagues.",
    },
  },
  attrition: {
    id: "attrition",
    metricType: "attrition",
    title: "Turnover & Attrition Rate",
    shortTitle: "Attrition Rate",
    unit: "%",
    parityBenchmark: 0.0,
    parityLabel: "Benchmark Parity",
    summarySentence:
      "Measures departures and turnover velocity across demographic cohorts to detect retention risks and climate issues.",
    definition:
      "Attrition rate is the percentage of employees in a demographic segment who departed during the reporting timeframe (leavers / headcount). Reference cohort turnover is evaluated concurrently.",
    interpretation: {
      parity: "Turnover matching institutional average (~4.2%) indicates stable retention.",
      favorable: "Lower turnover velocity indicates strong engagement and retention.",
      unfavorable:
        "Elevated rates (e.g. >15%) signal potential retention friction or adverse workplace climate.",
    },
    workedExample: {
      context:
        "Tracking departures in Natural Sciences over the prior academic year (60 faculty members).",
      cohortA: "Non-binary cohort: Headcount = 10, leavers = 3. Attrition rate = 3 / 10 = 30.0%.",
      cohortB:
        "Reference cohort: Headcount = 50, leavers = 5. Reference turnover = 5 / 50 = 10.0%.",
      calculation:
        "Attrition Differential = 30.0% - 10.0% = +20.0 percentage points excess turnover",
      result: "30.0% Attrition",
      interpretation:
        "Non-binary staff attrited at 30.0%, which is three times the turnover rate of the departmental reference cohort (10.0%).",
    },
  },
};

export const VALID_METRICS: MetricParam[] = [
  "representation",
  "promotion-gap",
  "pay-gap",
  "attrition",
];

export function isMetricParam(param: string): param is MetricParam {
  return VALID_METRICS.includes(param as MetricParam);
}
