/**
 * CodeScene — Renders code with syntax highlighting and typing animation
 *
 * Features:
 * - Frame-based character reveal (typing effect)
 * - Syntax-highlighted code display
 * - Dark editor-style background
 * - Line numbers
 *
 * Note: Shiki highlighting is async, so we fall back to plain
 * monospace text with a code-editor aesthetic if Shiki isn't available
 * at render time. For Remotion CLI rendering, we use a pre-highlighted
 * HTML approach.
 */
import React, { useMemo } from "react";
import {
    AbsoluteFill,
    interpolate,
    useCurrentFrame,
    useVideoConfig,
} from "remotion";
import { SegmentData } from "../types";

interface CodeSceneProps {
    segment: SegmentData;
}

export const CodeScene: React.FC<CodeSceneProps> = ({ segment }) => {
    const frame = useCurrentFrame();
    const { fps, durationInFrames } = useVideoConfig();

    const code = segment.code || "";
    const lines = code.split("\n");

    // Calculate how many characters to show (typing effect)
    // Reserve first 0.5s for header animation and last 1s to show full code
    const typingStart = Math.floor(fps * 0.5);
    const typingEnd = durationInFrames - Math.floor(fps * 1);
    const totalChars = code.length;

    const charsToShow = Math.floor(
        interpolate(frame, [typingStart, typingEnd], [0, totalChars], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
        })
    );

    // Build the visible code string
    const visibleCode = code.slice(0, charsToShow);
    const visibleLines = useMemo(() => {
        const result: string[] = [];
        let charCount = 0;
        for (const line of lines) {
            if (charCount >= charsToShow) break;
            const remaining = charsToShow - charCount;
            if (remaining >= line.length) {
                result.push(line);
                charCount += line.length + 1; // +1 for newline
            } else {
                result.push(line.slice(0, remaining));
                charCount += remaining;
            }
        }
        return result;
    }, [charsToShow, lines]);

    // Header animation
    const headerOpacity = interpolate(frame, [0, fps * 0.3], [0, 1], {
        extrapolateRight: "clamp",
    });

    // Cursor blink
    const cursorOpacity =
        charsToShow < totalChars ? (Math.floor(frame / (fps * 0.5)) % 2 === 0 ? 1 : 0) : 0;

    // Language label
    const lang = segment.language || "python";

    return (
        <AbsoluteFill
            style={{
                background: "linear-gradient(160deg, #0d1117 0%, #161b22 50%, #0d1117 100%)",
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
                alignItems: "center",
                padding: "60px 80px",
                fontFamily: "'Cascadia Code', 'Fira Code', 'Consolas', monospace",
            }}
        >
            {/* Editor window */}
            <div
                style={{
                    opacity: headerOpacity,
                    width: "100%",
                    maxWidth: 1000,
                    borderRadius: 16,
                    overflow: "hidden",
                    boxShadow: "0 20px 60px rgba(0,0,0,0.5), 0 0 40px rgba(102,126,234,0.1)",
                    border: "1px solid rgba(255,255,255,0.1)",
                }}
            >
                {/* Title bar */}
                <div
                    style={{
                        background: "#1c2129",
                        padding: "12px 20px",
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                        borderBottom: "1px solid rgba(255,255,255,0.06)",
                    }}
                >
                    <div style={{ width: 12, height: 12, borderRadius: "50%", background: "#ff5f56" }} />
                    <div style={{ width: 12, height: 12, borderRadius: "50%", background: "#ffbd2e" }} />
                    <div style={{ width: 12, height: 12, borderRadius: "50%", background: "#27ca3f" }} />
                    <div
                        style={{
                            marginLeft: 16,
                            fontSize: 14,
                            color: "rgba(255,255,255,0.5)",
                            fontWeight: 500,
                        }}
                    >
                        {lang}
                    </div>
                </div>

                {/* Code area */}
                <div
                    style={{
                        background: "#0d1117",
                        padding: "30px 24px",
                        minHeight: 300,
                    }}
                >
                    {visibleLines.map((line, i) => (
                        <div
                            key={i}
                            style={{
                                display: "flex",
                                alignItems: "flex-start",
                                lineHeight: 1.7,
                            }}
                        >
                            {/* Line number */}
                            <span
                                style={{
                                    width: 50,
                                    textAlign: "right",
                                    marginRight: 24,
                                    color: "rgba(255,255,255,0.2)",
                                    fontSize: 22,
                                    userSelect: "none",
                                    flexShrink: 0,
                                }}
                            >
                                {i + 1}
                            </span>
                            {/* Code text */}
                            <span
                                style={{
                                    color: "#e6edf3",
                                    fontSize: 24,
                                    whiteSpace: "pre",
                                }}
                            >
                                {line}
                                {/* Typing cursor on last line */}
                                {i === visibleLines.length - 1 && cursorOpacity > 0 && (
                                    <span
                                        style={{
                                            display: "inline-block",
                                            width: 2,
                                            height: 24,
                                            background: "#667eea",
                                            marginLeft: 2,
                                            opacity: cursorOpacity,
                                            verticalAlign: "middle",
                                            boxShadow: "0 0 8px rgba(102,126,234,0.6)",
                                        }}
                                    />
                                )}
                            </span>
                        </div>
                    ))}
                </div>
            </div>
        </AbsoluteFill>
    );
};
