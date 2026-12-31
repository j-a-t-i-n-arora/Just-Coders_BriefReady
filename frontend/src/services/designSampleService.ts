const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export interface DesignSample {
  id: string;
  project_category: string;
  domain: "Web" | "Mobile" | "Branding" | "Other";
  name: string;
  tagline: string;
  description: string;
  preview_url: string;
  design_data: {
    storage_path: string;
    visual_style: string;
    source_filename: string;
  };
  display_order: number;
}

export interface DesignSamplesResponse {
  message: string;
  domain: string;
  project_category: string | null;
  visual_style: string | null;
  design_samples: DesignSample[];
}

export async function fetchDesignSamples(
  domain?: string,
  projectCategory?: string,
  visualStyle?: string
): Promise<DesignSamplesResponse> {
  const params = new URLSearchParams();

  if (domain) params.set("domain", domain);
  if (projectCategory) params.set("project_category", projectCategory);
  if (visualStyle) params.set("visual_style", visualStyle);

  const response = await fetch(
    `${API_BASE_URL}/design-samples?${params.toString()}`
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to fetch design samples."
    );
  }

  return data as DesignSamplesResponse;
}

export interface DesignSampleFiltersResponse {
  message: string;
  domain: string;
  categories: string[];
  visual_styles: string[];
  total_categories: number;
  total_visual_styles: number;
}

export async function fetchDesignSampleFilters(
  domain: string
): Promise<DesignSampleFiltersResponse> {
  const params = new URLSearchParams();
  params.set("domain", domain);

  const response = await fetch(
    `${API_BASE_URL}/design-samples/filters?${params.toString()}`
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Unable to fetch design filters.");
  }

  return data as DesignSampleFiltersResponse;
}

export const FIXED_VISUAL_STYLES = [
  "minimal_and_clean",
  "modern_and_premium",
  "bold_and_vibrant",
  "elegant_and_luxury",
  "playful_and_creative",
  "professional_and_corporate",
] as const;

export function normalizeVisualStyle(value: string): string | null {
  const style = value.toLowerCase().replace(/[^a-z]/g, "");

  if (style.includes("minimal") || style.includes("minial")) {
    return "minimal_and_clean";
  }

  if (style.includes("modern") || style.includes("mordern")) {
    return "modern_and_premium";
  }

  if (style.includes("bold") || style.includes("vibrant") || style.includes("vobrant")) {
    return "bold_and_vibrant";
  }

  if (style.includes("elegant") || style.includes("luxury")) {
    return "elegant_and_luxury";
  }

  if (style.includes("playful") || style.includes("creative") || style.includes("creatice")) {
    return "playful_and_creative";
  }

  if (style.includes("professional") || style.includes("proffesional") || style.includes("profesional") || style.includes("corporate")) {
    return "professional_and_corporate";
  }

  return null;
}

export function normalizeProjectCategory(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

export function getPresetStyle(
  presetName: string,
  projectCategory: string
): string | null {
  const normalizedName = normalizeProjectCategory(presetName);
  const category = normalizeProjectCategory(projectCategory);

  const prefix = `${category}_`;

  if (!normalizedName.startsWith(prefix)) {
    return null;
  }

  const stylePart = normalizedName.slice(prefix.length);

  return normalizeVisualStyle(stylePart);
}