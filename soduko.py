import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageDraw, ImageFont
import argparse
import os

class SudokuSolver:
    def __init__(self):
        self.grid = [[0 for _ in range(9)] for _ in range(9)]
        
    def is_valid(self, grid, row, col, num):
        """Check if placing num at grid[row][col] is valid"""
        # Check row
        for x in range(9):
            if grid[row][x] == num:
                return False
        
        # Check column
        for x in range(9):
            if grid[x][col] == num:
                return False
        
        # Check 3x3 box
        start_row = row - row % 3
        start_col = col - col % 3
        for i in range(3):
            for j in range(3):
                if grid[i + start_row][j + start_col] == num:
                    return False
        
        return True
    
    def solve_sudoku(self, grid):
        """Solve Sudoku using backtracking"""
        for i in range(9):
            for j in range(9):
                if grid[i][j] == 0:
                    for num in range(1, 10):
                        if self.is_valid(grid, i, j, num):
                            grid[i][j] = num
                            if self.solve_sudoku(grid):
                                return True
                            grid[i][j] = 0
                    return False
        return True

class SudokuImageProcessor:
    def __init__(self):
        self.solver = SudokuSolver()
        
    def preprocess_image(self, image_path):
        """Preprocess the image to extract the Sudoku grid"""
        # Read the image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image from {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply adaptive threshold
        thresh = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                     cv2.THRESH_BINARY_INV, 11, 2)
        
        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Find the largest contour (should be the Sudoku grid)
        largest_contour = max(contours, key=cv2.contourArea)
        
        # Get bounding rectangle
        x, y, w, h = cv2.boundingRect(largest_contour)
        
        # Extract the grid region
        grid_img = gray[y:y+h, x:x+w]
        
        # Resize to standard size for better OCR
        grid_img = cv2.resize(grid_img, (450, 450))
        
        return grid_img, (x, y, w, h), img
    
    def extract_grid_numbers(self, grid_img):
        """Extract numbers from the Sudoku grid using improved OCR"""
        grid = [[0 for _ in range(9)] for _ in range(9)]
        
        # Divide the grid into 9x9 cells
        cell_height = grid_img.shape[0] // 9
        cell_width = grid_img.shape[1] // 9
        
        for i in range(9):
            for j in range(9):
                # Extract individual cell with better padding
                y1 = i * cell_height + 3
                y2 = (i + 1) * cell_height - 3
                x1 = j * cell_width + 3
                x2 = (j + 1) * cell_width - 3
                
                cell = grid_img[y1:y2, x1:x2]
                
                # Apply improved preprocessing for better OCR
                processed_cell = self._preprocess_cell_for_ocr(cell)
                
                # Try multiple OCR approaches for better accuracy
                recognized_digit = self._recognize_digit_with_fallback(processed_cell, i, j)
                
                # Apply post-processing validation specifically for number 9
                validated_digit = self._validate_digit_recognition(recognized_digit, processed_cell, i, j)
                
                grid[i][j] = validated_digit
        
        return grid
    
    def _preprocess_cell_for_ocr(self, cell):
        """Apply advanced preprocessing to improve OCR accuracy"""
        # Resize to even larger size for better OCR (increased further)
        cell = cv2.resize(cell, (100, 100), interpolation=cv2.INTER_CUBIC)
        
        # Try both light and aggressive noise reduction
        # Light denoising first
        cell_denoised = cv2.fastNlMeansDenoising(cell)
        
        # Apply bilateral filter for edge preservation
        cell_filtered = cv2.bilateralFilter(cell_denoised, 9, 75, 75)
        
        # Try multiple thresholding approaches and pick the best one
        thresh_methods = [
            cv2.adaptiveThreshold(cell_filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2),
            cv2.adaptiveThreshold(cell_filtered, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 2),
        ]
        
        # Choose the threshold that gives the most connected components (likely digits)
        best_thresh = thresh_methods[0]
        max_components = 0
        
        for thresh in thresh_methods:
            # Count connected components
            num_labels, _ = cv2.connectedComponents(thresh)
            if num_labels > max_components and num_labels < 10:  # Not too many (noise)
                max_components = num_labels
                best_thresh = thresh
        
        cell = best_thresh
        
        # Apply morphological operations to clean up the image
        kernel = np.ones((2, 2), np.uint8)
        cell = cv2.morphologyEx(cell, cv2.MORPH_CLOSE, kernel)
        cell = cv2.morphologyEx(cell, cv2.MORPH_OPEN, kernel)
        
        # Ensure black text on white background
        if np.mean(cell) < 127:
            cell = cv2.bitwise_not(cell)
        
        # Add some padding around the digit to help OCR
        cell = cv2.copyMakeBorder(cell, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255)
        
        return cell
    
    def _recognize_digit_with_fallback(self, cell, row=None, col=None):
        """Try multiple OCR configurations for better recognition with focus on 5 vs 9"""
        # Enhanced configs with better digit discrimination
        configs = [
            # High confidence configs - more conservative
            {'config': r'--oem 3 --psm 10 -c tessedit_char_whitelist=123456789', 'priority': 'high'},
            {'config': r'--oem 3 --psm 8 -c tessedit_char_whitelist=123456789', 'priority': 'high'},
            # Single character recognition with whitelist
            {'config': r'--oem 1 --psm 10 -c tessedit_char_whitelist=123456789', 'priority': 'high'},
            # Fallback configs without whitelist (for edge cases)
            {'config': r'--oem 3 --psm 10', 'priority': 'medium'},
            {'config': r'--oem 3 --psm 8', 'priority': 'low'},
        ]
        
        recognized_digits = []
        original_texts = []
        high_priority_digits = []
        
        for config_info in configs:
            try:
                original_text = pytesseract.image_to_string(cell, config=config_info['config']).strip()
                original_texts.append(original_text)
                
                # Clean up common OCR mistakes
                cleaned_text = self._clean_ocr_result(original_text)
                
                # Log corrections for number 9
                if original_text != cleaned_text and cleaned_text == '9':
                    print(f"OCR Correction at cell ({row},{col}): '{original_text}' → '9'")
                
                if cleaned_text.isdigit() and 1 <= int(cleaned_text) <= 9:
                    digit = int(cleaned_text)
                    recognized_digits.append(digit)
                    
                    # Give more weight to high priority configs
                    if config_info['priority'] == 'high':
                        high_priority_digits.append(digit)
                        
            except:
                continue
        
        # Return the most common digit, with preference for high priority results
        if high_priority_digits:
            from collections import Counter
            digit_counts = Counter(high_priority_digits)
            most_common_digit = digit_counts.most_common(1)[0][0]
        elif recognized_digits:
            from collections import Counter
            digit_counts = Counter(recognized_digits)
            most_common_digit = digit_counts.most_common(1)[0][0]
        else:
            return 0  # Empty cell
        
        # Log when we found a digit 9 or 5 (for debugging)
        if most_common_digit in [5, 9] and row is not None and col is not None:
            print(f"Detected digit {most_common_digit} at cell ({row},{col}) from texts: {original_texts}")
        
        return most_common_digit
    
    def _clean_ocr_result(self, text):
        """Clean up common OCR mistakes with careful attention to 5 vs 9 confusion"""
        # Handle common OCR mistakes BEFORE removing non-digits
        # Based on real OCR testing, be more conservative with corrections
        
        # Full word replacements (most specific first)
        word_replacements = {
            'zee': '9',
            'zoe': '9', 
            'QQ': '9',
            'og': '9',
            'qq': '9',
            'OO': '0',
            'oo': '0',
        }
        
        # Apply word replacements first
        corrected_text = text.lower()
        for mistake, correction in word_replacements.items():
            corrected_text = corrected_text.replace(mistake.lower(), correction)
        
        # Character-level replacements - BE MORE CONSERVATIVE
        # Remove problematic mappings that could confuse 5 and 9
        char_mistakes = {
            # Only map very clear character mistakes
            'g': '9',  # Only when it's clearly a 9 misread as g
            'q': '9',  # Only when it's clearly a 9 misread as q
            'G': '9',
            'Q': '9',
            'o': '0',
            'O': '0',
            'l': '1',
            'I': '1',
            # Remove S->5 mapping as it might interfere with 5 vs 9 distinction
            # 'S': '5',  # REMOVED - too aggressive
            # 's': '5',  # REMOVED - too aggressive
            'Z': '2',
            'z': '2'
        }
        
        # Apply character corrections more carefully
        for mistake, correction in char_mistakes.items():
            # Only apply if the entire text matches the mistake pattern
            if corrected_text == mistake.lower():
                corrected_text = correction
            else:
                # For partial matches, be more conservative
                corrected_text = corrected_text.replace(mistake, correction)
        
        # Now remove any remaining non-digit characters
        corrected_text = ''.join(filter(str.isdigit, corrected_text))
        
        return corrected_text
    
    def _validate_digit_recognition(self, digit, cell_image, row=None, col=None):
        """Additional validation for common digit recognition errors"""
        if digit == 0:
            return 0
        
        # Special validation for number 9 using shape analysis
        if digit in [6, 9]:
            validated_digit = self._distinguish_6_and_9(cell_image, digit)
            
            # Log when we change 6 to 9 or vice versa
            if validated_digit != digit and row is not None and col is not None:
                print(f"Shape analysis correction at cell ({row},{col}): {digit} → {validated_digit}")
            
            return validated_digit
        
        # NEW: Special validation for 5 vs 9 confusion
        if digit in [5, 9]:
            validated_digit = self._distinguish_5_and_9(cell_image, digit)
            
            # Log when we change 5 to 9 or vice versa
            if validated_digit != digit and row is not None and col is not None:
                print(f"5 vs 9 correction at cell ({row},{col}): {digit} → {validated_digit}")
            
            return validated_digit
        
        return digit
    
    def _distinguish_6_and_9(self, cell_image, suggested_digit):
        """Use image analysis to distinguish between 6 and 9"""
        try:
            # Find contours in the cell
            contours, _ = cv2.findContours(cv2.bitwise_not(cell_image), 
                                         cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return suggested_digit
            
            # Get the largest contour (the digit)
            largest_contour = max(contours, key=cv2.contourArea)
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(largest_contour)
            
            if h == 0:
                return suggested_digit
            
            # Calculate center of mass for the digit
            M = cv2.moments(largest_contour)
            if M["m00"] == 0:
                return suggested_digit
            
            center_y = int(M["m01"] / M["m00"])
            
            # For digit 9, the center of mass should be in the upper portion
            # For digit 6, the center of mass should be in the lower portion
            relative_center = (center_y - y) / h
            
            # If center of mass is in upper half, it's likely a 9
            # If center of mass is in lower half, it's likely a 6
            if relative_center < 0.45:
                return 9
            elif relative_center > 0.55:
                return 6
            else:
                # If unclear, trust the OCR result
                return suggested_digit
                
        except Exception:
            # If analysis fails, return the OCR suggestion
            return suggested_digit
    
    def _distinguish_5_and_9(self, cell_image, suggested_digit):
        """Use image analysis to distinguish between 5 and 9"""
        try:
            # Find contours in the cell
            contours, _ = cv2.findContours(cv2.bitwise_not(cell_image), 
                                         cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return suggested_digit
            
            # Get the largest contour (the digit)
            largest_contour = max(contours, key=cv2.contourArea)
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(largest_contour)
            
            if h == 0 or w == 0:
                return suggested_digit
            
            # Create a mask for the digit
            mask = np.zeros(cell_image.shape, dtype=np.uint8)
            cv2.drawContours(mask, [largest_contour], -1, 255, -1)
            
            # Analyze different regions of the digit
            third_height = h // 3
            
            # Top third region
            top_region = mask[y:y+third_height, x:x+w]
            top_pixels = np.sum(top_region > 0)
            
            # Middle third region  
            middle_region = mask[y+third_height:y+2*third_height, x:x+w]
            middle_pixels = np.sum(middle_region > 0)
            
            # Bottom third region
            bottom_region = mask[y+2*third_height:y+h, x:x+w]
            bottom_pixels = np.sum(bottom_region > 0)
            
            # Check for horizontal features in the middle region
            # Number 5 typically has a horizontal line in the middle
            # Number 9 has a circular top part
            
            # Analyze horizontal vs vertical pixel distribution
            total_pixels = top_pixels + middle_pixels + bottom_pixels
            if total_pixels == 0:
                return suggested_digit
            
            # Calculate ratios
            top_ratio = top_pixels / total_pixels
            middle_ratio = middle_pixels / total_pixels
            bottom_ratio = bottom_pixels / total_pixels
            
            # Digit 5 characteristics:
            # - More uniform distribution across all three regions
            # - Strong horizontal features
            # - Less circular in top
            
            # Digit 9 characteristics:
            # - More weight in top region (circular part)
            # - Less weight in bottom region
            # - More circular overall
            
            # Check for circularity in the top region
            top_contour_area = cv2.contourArea(largest_contour)
            top_hull = cv2.convexHull(largest_contour)
            top_hull_area = cv2.contourArea(top_hull)
            
            if top_hull_area > 0:
                solidity = top_contour_area / top_hull_area
            else:
                solidity = 0
            
            # Decision logic:
            # If high top ratio and high solidity (circular), likely 9
            # If more uniform distribution and lower solidity, likely 5
            
            if top_ratio > 0.45 and solidity > 0.7:
                # Likely a 9 - circular top, heavy in top region
                return 9
            elif middle_ratio > 0.35 and top_ratio < 0.4:
                # Likely a 5 - more weight in middle, less circular
                return 5
            else:
                # Fall back to original suggestion
                return suggested_digit
                
        except Exception as e:
            print(f"Error in 5 vs 9 analysis: {e}")
            return suggested_digit
    
    def draw_solution(self, original_img, solved_grid, original_grid, bbox):
        """Draw the solution on the original image"""
        img = original_img.copy()
        x, y, w, h = bbox
        
        # Calculate cell dimensions
        cell_width = w / 9
        cell_height = h / 9
        
        # Try to load a font, fallback to default if not available
        try:
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = min(cell_width, cell_height) / 40
            thickness = max(1, int(font_scale * 2))
        except:
            font_scale = 0.8
            thickness = 2
        
        # Draw the solution numbers
        for i in range(9):
            for j in range(9):
                if original_grid[i][j] == 0:  # Only fill empty cells
                    number = str(solved_grid[i][j])
                    
                    # Calculate position for the number
                    text_x = int(x + j * cell_width + cell_width * 0.4)
                    text_y = int(y + i * cell_height + cell_height * 0.7)
                    
                    # Draw the number in red color
                    cv2.putText(img, number, (text_x, text_y), font, 
                              font_scale, (0, 0, 255), thickness)
        
        return img
    
    def solve_from_image(self, image_path, output_path=None):
        """Main function to solve Sudoku from image"""
        print(f"Processing image: {image_path}")
        
        # Step 1: Preprocess image
        print("Step 1: Preprocessing image...")
        grid_img, bbox, original_img = self.preprocess_image(image_path)
        
        # Step 2: Extract numbers using OCR
        print("Step 2: Extracting numbers using OCR...")
        original_grid = self.extract_grid_numbers(grid_img)
        
        print("Extracted grid:")
        self.print_grid(original_grid)
        
        # Step 3: Solve the Sudoku
        print("Step 3: Solving Sudoku...")
        solved_grid = [row[:] for row in original_grid]  # Create a copy
        
        if self.solver.solve_sudoku(solved_grid):
            print("Sudoku solved successfully!")
            print("Solution:")
            self.print_grid(solved_grid)
        else:
            print("No solution found! Please check if the extracted numbers are correct.")
            return None
        
        # Step 4: Draw solution on original image
        print("Step 4: Drawing solution on image...")
        result_img = self.draw_solution(original_img, solved_grid, original_grid, bbox)
        
        # Step 5: Save result
        if output_path is None:
            name, ext = os.path.splitext(image_path)
            output_path = f"{name}_solved{ext}"
        
        cv2.imwrite(output_path, result_img)
        print(f"Result saved to: {output_path}")
        
        return output_path
    
    def print_grid(self, grid):
        """Print the grid in a readable format"""
        for i in range(9):
            if i % 3 == 0 and i != 0:
                print("------+-------+------")
            for j in range(9):
                if j % 3 == 0 and j != 0:
                    print("| ", end="")
                print(f"{grid[i][j] if grid[i][j] != 0 else '.'} ", end="")
            print()

def main():
    parser = argparse.ArgumentParser(description='Solve Sudoku from image')
    parser.add_argument('image_path', help='Path to the Sudoku image')
    parser.add_argument('-o', '--output', help='Output path for the solved image')
    
    args = parser.parse_args()
    
    # Check if image file exists
    if not os.path.exists(args.image_path):
        print(f"Error: Image file '{args.image_path}' not found!")
        return
    
    # Create solver instance
    processor = SudokuImageProcessor()
    
    try:
        # Solve the Sudoku
        result_path = processor.solve_from_image(args.image_path, args.output)
        
        if result_path:
            print(f"\n✅ Success! Solved image saved to: {result_path}")
        else:
            print("\n❌ Failed to solve the Sudoku puzzle.")
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")

if __name__ == "__main__":
    main()
