import pyautogui as gui
import numpy as np
import cv2
import botBrain as bot


x = 1070
y = 185
h = 500
w = 500
boardRegion = (x, y, h, w)

def GetBoard(region=None):
    if region:
        screenshot = gui.screenshot(region=region)
    else:
        screenshot = gui.screenshot()

    screenshot_np = np.array(screenshot)

    screenshot_bgr = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR)

    return screenshot_bgr

def MakeTemplates(cropSize=62):
    templates = {}
    picesFiles = {
        'P': 'Resources/white_pawn.png',
        'B': 'Resources/white_bishop.png',
        'N': 'Resources/white_knight.png',
        'R': 'Resources/white_rook.png',
        'Q': 'Resources/white_queen.png',
        'K': 'Resources/white_king.png',
        'p': 'Resources/black_pawn.png',
        'b': 'Resources/black_bishop.png',
        'n': 'Resources/black_knight.png',
        'r': 'Resources/black_rook.png',
        'q': 'Resources/black_queen.png',
        'k': 'Resources/black_king.png',
    }

    for name, path in picesFiles.items():
        try:
            img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if img is None:
                print(f"could not found {path}")
                continue
            if img.shape[2] != 4:
                print(f"image not right")
                continue
            bgr = cv2.resize(img[:, :, :3], (cropSize, cropSize))
            mask = cv2.resize(img[:, :, 3], (cropSize, cropSize))
            templates[name] = (bgr, mask)
        except Exception as e:
            print(f"could not load {path}, {e}")

    return templates

def GetSquareCenter(boardRegion, rows=8, cols=8):
    regionLeft, regionTop, regionW, regionH = boardRegion
    sqW = regionW / cols
    sqH = regionH / rows

    centers = []
    for r in range(rows):
        rowCenters = []
        for c in range(cols):
            cx = regionLeft + (c + 0.5) * sqW
            cy = regionTop + (r + 0.5) * sqH
            rowCenters.append((round(cx), round(cy)))
        centers.append(rowCenters)
    return centers

def SplitBoard(boardImage, cropSize=62, rows=8, cols=8):
    h, w = boardImage.shape[:2]
    sqH = h / rows
    sqW = w / cols
    half = cropSize // 2

    squares = []
    for r in range(rows):
        rowSquares = []
        for c in range(cols):
            cx = (c + 0.5) * sqW
            cy = (r + 0.5) * sqH

            top = round(cy - half)
            bottom = top + cropSize
            left = round(cx - half)
            right = left + cropSize

            top = max(0, top)
            bottom = min(h, bottom)
            left = max(0, left)
            right = min(w, right)

            rowSquares.append(boardImage[top:bottom, left:right])
        squares.append(rowSquares)
    return squares

def GetMask(square, chromaThresh=15):
    img = square.astype(int)
    chroma = img.max(axis=2) - img.min(axis=2)
    mask = (chroma < chromaThresh).astype(np.uint8) * 255

    nucleu = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, nucleu)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, nucleu)

    return mask

def IdentifySquare(square, templates, minFill=0.05, treshold=0.7):
    mask = GetMask(square)
    fill = cv2.countNonZero(mask) / mask.size

    if fill < minFill:
        return None

    bestName = None
    bestScore = -1.0

    for name, (temBgr, temMask) in templates.items():
        temBin = temMask > 127
        canBin = mask > 127

        inter = np.logical_and(temBin, canBin).sum()
        union = np.logical_or(temBin, canBin).sum()

        interOverUnion = inter / union if union > 0 else 0

        if interOverUnion > bestScore:
            bestScore = interOverUnion
            bestName = name

    if bestScore < treshold:
        return None

    # shape alone can't tell white piece from black piece of the same type,
    # so i use brightness of the actual pixels to pick the color

    pieceType = bestName.lower()
    bri = sum(cv2.mean(square, mask)[:3]) / 3

    w_bgr, w_mask = templates[pieceType.upper()]
    b_bgr, b_mask = templates[pieceType.lower()]
    w_bri = sum(cv2.mean(w_bgr, w_mask)[:3]) / 3
    b_bri = sum(cv2.mean(b_bgr, b_mask)[:3]) / 3

    if abs(bri - w_bri) <= abs(bri - b_bri):
        return pieceType.upper()
    return pieceType.lower()

def BuildBoard(boardImage, templates, cropSize=62):
    squares = SplitBoard(boardImage, cropSize)
    state = []
    for row in squares:
        stateRow = []
        for sq in row:
            stateRow.append(IdentifySquare(sq, templates))
        state.append(stateRow)

    return state

def StateToFEN(state, orientation, turn='w', castling='KQkq', en_passant='-', halfmove='0', fullmove='1'):
    if orientation == 'white_bottom':
        ranks = state
    else:
        ranks = [list(reversed(row)) for row in reversed(state)]
    
    fenRows = []
    for row in ranks:
        emptyCount = 0
        fenRow = ""

        for piece in row:
            if piece is None or piece == '.':
                emptyCount += 1
            else:
                if emptyCount > 0:
                    fenRow += str(emptyCount)
                    emptyCount = 0
                
                fenRow += piece
        if emptyCount > 0:
            fenRow += str(emptyCount)

        fenRows.append(fenRow)

    boardFen = '/'.join(fenRows)

    fullFen = f"{boardFen} {turn} {castling} {en_passant} {halfmove} {fullmove}"

    return fullFen

def DetectOrientation(state):
    bottomPieces = [p for p in (state[6] + state[7]) if p is not None]
    if not bottomPieces:
        return 'white_bottom'

    wCount = sum(1 for p in bottomPieces if p.isupper())
    bCount = sum(1 for p in bottomPieces if p.islower())

    return 'white_bottom' if wCount >= bCount else 'black_bottom'
 
def PrintBoardState(state):
    for row in state:
        print(' '.join(p if p else '.' for p in row))

def GetState():
    boardImage = GetBoard(boardRegion)

    #cv2.imshow('Chess Board', boardImage)
    #cv2.waitKey(0)
    #cv2.destroyAllWindows()

    cv2.imwrite( 'Resources/opencv_screenshot.png', boardImage)

    templates = MakeTemplates()

    state = BuildBoard(boardImage, templates)

    return state

def GetSquareFromCoord(centers, coord, orientation, rows=8, cols=8):
    file_letter = coord[0].lower()
    rank = int(coord[1:])
    fileIndex = ord(file_letter) - ord('a')

    if orientation == 'white_bottom':
        col = fileIndex
        row = rows - rank
    else:
        col = cols - 1 - fileIndex
        row = rank - 1

    return centers[row][col]

def GetPosStartEnd(boardRegion, orientation):
    centers = GetSquareCenter(boardRegion)

    move = str(bot.main())[:4]
    startM = move[:2]
    endM = move[2:4]

    startPos= GetSquareFromCoord(centers, startM, orientation)
    endPos = GetSquareFromCoord(centers, endM, orientation)
    sx, sy = startPos
    ex, ey = endPos

    return sx, sy, ex, ey

def CheckIfOppMoved(prevFen, orientation):
    state = GetState()
    newFen = StateToFEN(state, orientation).split(' ')[0]

    if newFen != prevFen.split(' ')[0]:
        return True, newFen
    return False, prevFen


def main():
    state = GetState()
    orientation = DetectOrientation(state)

    sx, sy, ex, ey = GetPosStartEnd(boardRegion, orientation)
    gui.click(sx, sy)
    gui.click(ex, ey)

if __name__ == "__main__":
    main()
