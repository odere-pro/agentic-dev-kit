const WORDS_IN_A_MINUTE = 200;

const wordsIn = (html: string): number =>
  html
    .replace(/<(script|style)[\s>].*?<\/\1>/gs, ' ')
    .replace(/<[^>]+>/g, ' ')
    .match(/[\p{L}\p{N}]\S*/gu)?.length ?? 0;

export function minutesOf(html: string): Map<string, number> {
  const parts = html.split(/(?=<section[^>]*\sdata-part=")/);
  return new Map(
    parts.flatMap((part): [string, number][] => {
      const number = /^<section[^>]*\sdata-part="([^"]+)"/.exec(part)?.[1];
      return number ? [[number, Math.max(1, Math.round(wordsIn(part) / WORDS_IN_A_MINUTE))]] : [];
    }),
  );
}
