import multiprocessing
multiprocessing.set_start_method('spawn', force=True)

def test():
    from app.core.document_parser import _parse_with_marker
    try:
        sections, toc = _parse_with_marker('/app/storage/documents/9ff46d46-6ad6-4df3-a58a-f64dc4881854_WirelessComm_Chp1-16_March32020.pdf')
        print('SUCCESS:', len(sections), 'sections')
        if sections:
            print('First title:', sections[0].get('metadata_json', {}).get('heading_title', 'NO TITLE')[:60])
    except Exception as e:
        print('ERROR:', type(e).__name__, str(e)[:200])

if __name__ == '__main__':
    test()
