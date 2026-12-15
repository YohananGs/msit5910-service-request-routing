import argparse
from pathlib import Path
from . import create_app

def main():
    parser = argparse.ArgumentParser(description='Unit 4 local synthetic routing prototype')
    parser.add_argument('--port', type=int, default=5000)
    parser.add_argument('--init', action='store_true', help='Initialize the demo and print local access instructions, then exit.')
    args = parser.parse_args()
    app = create_app()
    print('\nLOCAL SYNTHETIC DEMO — not a production server')
    print('Demo login details: instance/demo_credentials.txt (never commit this file).')
    print(f'Open http://127.0.0.1:{args.port}')
    if not args.init:
        app.run(host='127.0.0.1', port=args.port, debug=False, threaded=True)
if __name__ == '__main__':
    main()
