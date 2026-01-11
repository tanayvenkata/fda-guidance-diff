import cybersecurityRaw from './cybersecurity_diff.json';
import pccpRaw from './pccp_ai_diff.json';
import softwareRaw from './software_premarket_diff.json';

export type ChangeType = 'NEW' | 'REMOVED' | 'STRICTER' | 'EXPANDED' | 'CLARIFICATION' | 'EDITORIAL' | 'RESTRUCTURED' | 'MORE_LENIENT';

export interface Change {
    id: string;
    classification: ChangeType;
    impact: 'HIGH' | 'MEDIUM' | 'LOW';
    summary: string;
    before?: string;
    after?: string;
    section?: string;
    beforePages?: number[];
    afterPages?: number[];
}

export interface DiffComparison {
    id: string;
    title: string;
    sourceDoc: { title: string; year: string };
    targetDoc: { title: string; year: string };
    stats: {
        total: number;
        highImpact: number;
        breakdown: Partial<Record<ChangeType, number>>;
    };
    changes: Change[];
}

// Transform raw JSON change type to our ChangeType
function normalizeChangeType(raw: string): ChangeType {
    if (raw === 'NEW_REQUIREMENT') return 'NEW';
    return raw as ChangeType;
}

// Clean up preview text - remove useless content and PDF artifacts
function cleanPreview(preview: string | undefined): string | undefined {
    if (!preview) return undefined;
    let cleaned = preview.trim();

    // Remove sequences of 2+ dots (TOC artifacts, page breaks from PDF)
    cleaned = cleaned.replace(/\.{2,}/g, ' ');

    // Collapse multiple spaces
    cleaned = cleaned.replace(/\s+/g, ' ').trim();

    // Remove trailing dots/periods
    cleaned = cleaned.replace(/\.+$/, '').trim();

    // Filter if too short after cleaning or just dots/whitespace
    if (cleaned.length < 30) return undefined;
    if (/^[\s\.]+$/.test(cleaned)) return undefined;

    return cleaned;
}

// Deduplicate changes by summary, preferring entries with actual content
function deduplicateChanges(changes: any[]): any[] {
    const bestBySummary = new Map<string, any>();

    for (const c of changes) {
        const key = c.summary;
        const existing = bestBySummary.get(key);

        if (!existing) {
            bestBySummary.set(key, c);
        } else {
            // Prefer entry with longer preview content
            const existingLen = (existing.old_section?.preview?.length || 0) + (existing.new_section?.preview?.length || 0);
            const newLen = (c.old_section?.preview?.length || 0) + (c.new_section?.preview?.length || 0);

            if (newLen > existingLen) {
                bestBySummary.set(key, c);
            }
        }
    }

    return Array.from(bestBySummary.values());
}

// Transform raw diff JSON to component format
function transformDiff(
    raw: any,
    id: string,
    title: string,
    sourceYear: string,
    targetYear: string
): DiffComparison {
    // First deduplicate, then transform
    const dedupedChanges = deduplicateChanges(raw.changes);

    // Calculate stats from deduplicated changes
    const breakdown: Partial<Record<ChangeType, number>> = {};
    let highImpact = 0;

    for (const c of dedupedChanges) {
        const type = normalizeChangeType(c.change_type);
        breakdown[type] = (breakdown[type] || 0) + 1;
        if (c.impact === 'HIGH') highImpact++;
    }

    return {
        id,
        title,
        sourceDoc: { title: title, year: sourceYear },
        targetDoc: { title: title, year: targetYear },
        stats: {
            total: dedupedChanges.length,
            highImpact,
            breakdown
        },
        changes: dedupedChanges.map((c: any, i: number) => ({
            id: `${id}-${i}`,
            classification: normalizeChangeType(c.change_type),
            impact: c.impact,
            summary: c.summary,
            section: c.new_section?.heading || c.old_section?.heading || undefined,
            before: cleanPreview(c.old_section?.preview?.slice(0, 250)),
            after: cleanPreview(c.new_section?.preview?.slice(0, 250)),
            beforePages: c.old_section?.pages,
            afterPages: c.new_section?.pages
        }))
    };
}

export const diffs: DiffComparison[] = [
    transformDiff(
        cybersecurityRaw,
        'cybersecurity',
        'Cybersecurity in Medical Devices',
        '2014',
        '2023'
    ),
    transformDiff(
        pccpRaw,
        'pccp-ai',
        'AI/ML: Predetermined Change Control Plans',
        '2023',
        '2024'
    ),
    transformDiff(
        softwareRaw,
        'software-premarket',
        'Software: Content of Premarket Submissions',
        '2005',
        '2023'
    )
];
