import type { Provider } from './chat-provider';
export const modelFamilies:Record<Provider,readonly string[]>={
 gemini:['Flash','Flash Lite','Pro'],
 openai:['Sol','Astra'],
 claude:['Haiku','Sonnet','Opus'],
};
export const familyModel=(name:string)=>`family:${name.toLowerCase().replaceAll(' ','-')}`;
