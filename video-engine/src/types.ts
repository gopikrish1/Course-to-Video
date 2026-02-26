/**
 * Shared TypeScript types for segment data consumed by Remotion components.
 */

export type SegmentType = "slide" | "code" | "diagram";

export interface SegmentData {
    id: string;
    type: SegmentType;
    script: string;

    // slide-specific
    visual?: "bullet_points" | "title_only" | "quote";
    title?: string;
    bullet_points?: string[];

    // code-specific
    code?: string;
    language?: string;

    // diagram-specific
    diagram?: string;
    svg_path?: string;
}

export interface TimelineSegment {
    segment_id: string;
    duration: number;
    audio_path: string;
}

export interface TimelineData {
    segments: TimelineSegment[];
    fps: number;
}

export interface CourseVideoData {
    title: string;
    segments: SegmentData[];
    timeline: TimelineData;
    job_id: string;
}
