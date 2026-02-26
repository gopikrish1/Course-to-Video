/**
 * SlideScene — Renders bullet-point or title slides
 *
 * Features:
 * - Smooth fade-in and slide-up animations
 * - Gradient backgrounds with glassmorphism
 * - Staggered bullet point reveals
 */
import React from "react";
import {
    AbsoluteFill,
    interpolate,
    useCurrentFrame,
    useVideoConfig,
} from "remotion";
import { SegmentData } from "../types";

interface SlideSceneProps {
    segment: SegmentData;
}

export const SlideScene: React.FC<SlideSceneProps> = ({ segment }) => {
    const frame = useCurrentFrame();
    const { fps } = useVideoConfig();

    // Title animation
    const titleOpacity = interpolate(frame, [0, fps * 0.5], [0, 1], {
        extrapolateRight: "clamp",
    });
    const titleY = interpolate(frame, [0, fps * 0.5], [30, 0], {
        extrapolateRight: "clamp",
    });

    return (
        <AbsoluteFill
            style={{
                background: "linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%)",
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
                alignItems: "center",
                padding: "80px 100px",
                fontFamily: "'Segoe UI', 'Inter', sans-serif",
            }}
        >
            {/* Title */}
            {segment.title && (
                <div
                    style={{
                        opacity: titleOpacity,
                        transform: `translateY(${titleY}px)`,
                        fontSize: 56,
                        fontWeight: 700,
                        color: "#ffffff",
                        textAlign: "center",
                        marginBottom: 50,
                        letterSpacing: "-0.02em",
                        textShadow: "0 4px 20px rgba(0,0,0,0.3)",
                    }}
                >
                    {segment.title}
                </div>
            )}

            {/* Bullet Points */}
            {segment.bullet_points && (
                <div
                    style={{
                        display: "flex",
                        flexDirection: "column",
                        gap: 24,
                        width: "100%",
                        maxWidth: 900,
                    }}
                >
                    {segment.bullet_points.map((point, i) => {
                        const delay = fps * 0.5 + i * fps * 0.3;
                        const bulletOpacity = interpolate(
                            frame,
                            [delay, delay + fps * 0.4],
                            [0, 1],
                            { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
                        );
                        const bulletX = interpolate(
                            frame,
                            [delay, delay + fps * 0.4],
                            [-40, 0],
                            { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
                        );

                        return (
                            <div
                                key={i}
                                style={{
                                    opacity: bulletOpacity,
                                    transform: `translateX(${bulletX}px)`,
                                    display: "flex",
                                    alignItems: "flex-start",
                                    gap: 20,
                                }}
                            >
                                <div
                                    style={{
                                        width: 12,
                                        height: 12,
                                        borderRadius: "50%",
                                        background: "linear-gradient(135deg, #667eea, #764ba2)",
                                        marginTop: 12,
                                        flexShrink: 0,
                                        boxShadow: "0 0 15px rgba(102,126,234,0.5)",
                                    }}
                                />
                                <div
                                    style={{
                                        fontSize: 32,
                                        color: "rgba(255,255,255,0.9)",
                                        lineHeight: 1.5,
                                        fontWeight: 400,
                                    }}
                                >
                                    {point}
                                </div>
                            </div>
                        );
                    })}
                </div>
            )}

            {/* Bottom accent line */}
            <div
                style={{
                    position: "absolute",
                    bottom: 40,
                    left: "50%",
                    transform: "translateX(-50%)",
                    width: interpolate(frame, [0, fps], [0, 200], {
                        extrapolateRight: "clamp",
                    }),
                    height: 3,
                    background: "linear-gradient(90deg, #667eea, #764ba2)",
                    borderRadius: 2,
                }}
            />
        </AbsoluteFill>
    );
};
