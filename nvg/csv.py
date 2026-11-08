# Module containing functions to read CSV files used by the Amstrad CPC
# software archive on NVG, which contains the information stored in the
# file_id.diz file within each ZIP file in the archive
#
# These files can be downloaded from the archive at the URLs below:
# <https://ftp.nvg.ntnu.no/pub/cpc/00_table.csv>
# <https://ftp.nvg.ntnu.no/pub/cpc/cpcpower.csv>
#
# Initial version by Nicholas Campbell 2018-01-06
# Last update: 2023-04-14

import csv	# Intended to import Python's built-in CSV module
import datetime
import os.path
import re
import sys
import urllib.request

# Initialise variables used by functions

csv_field_names = ['Action','File Path','Size','TITLE',
	'COMPANY','YEAR','LANGUAGE','TYPE','SUBTYPE','TITLE SCREEN','CHEAT MODE',
	'PROTECTED','PROBLEMS','Upload Date','Uploader','COMMENTS',

	'ALSO KNOWN AS','ORIGINAL TITLE','PUBLISHER','RE-RELEASED BY',
	'PUBLICATION','PUBLISHER CODE','BARCODE','DL CODE','CRACKER','DEVELOPER',
	'AUTHOR','DESIGNER','ARTIST','MUSICIAN','MEMORY REQUIRED','PROTECTION',
	'RUN COMMAND']
file_id_diz_filename = 'file_id.diz'

ftp_hostname = 'ftp.nvg.ntnu.no'
ftp_nvg_csv_filepath = 'pub/cpc/00_table.csv'
ftp_cpcpower_csv_filepath = 'pub/cpc/cpcpower.csv'
ftp_author_aliases_csv_filepath = 'pub/cpc/author_aliases.csv'

# Functions

def download_csv_files(dest_dir=''):
	"""Download the CSV files from the NVG FTP site using HTTPS and write them to
local files.

Parameters:
dest_dir (str): The directory to download the CSV files to.

Returns:
Nothing.
"""
	# Check that the directory to download to exists; if it doesn't, then
	# create the directories
	if dest_dir != '' and not os.path.exists(dest_dir):
		os.makedirs(dest_dir)

	for csv_file in [ftp_nvg_csv_filepath, ftp_cpcpower_csv_filepath,
		ftp_author_aliases_csv_filepath]:
		csv_file_url = (f'https://{ftp_hostname}/' + csv_file)

		# Set the filepath to write the downloaded CSV file to
		if dest_dir:
			dest_filepath = dest_dir + os.sep + os.path.split(csv_file)[1]
		else:
			dest_filepath = os.path.split(csv_file)[1]

		# Download the file
		try:
			url_handle = urllib.request.urlopen(csv_file_url)
			download_bytes = url_handle.read()

			# Write the file to the specified filepath
			output_file_handle = open(dest_filepath, 'wb')
			output_file_handle.write(download_bytes)
			output_file_handle.close()

		# If a file cannot be downloaded, display an error message
		except urllib.error.HTTPError as http_error:
			print(f'Unable to download {csv_file_url}. The following error \
was encountered: ', file=sys.stderr)
			print(http_error, file=sys.stderr)
		except urllib.error.URLError as http_error:
			print(f'Unable to download {csv_file_url}. Please check that the \
URL is correct.', file=sys.stderr)

	return


def read_nvg_csv_file(csv_filepath):
	"""Read a CSV file in the format that is used by the Amstrad CPC software
archive on the NVG FTP site at <https://ftp.nvg.ntnu.no/pub/cpc/>.

The CSV file is assumed to be encoded in UTF-8.

Parameters:
csv_filename: The filepath of the CSV file.

Returns:
A dictionary containing filepaths as the keys, and a dictionary of field names
(e.g. 'TITLE', 'YEAR', 'PUBLISHER', 'AUTHOR') as the values.
"""
	file_data = {}

	line = 1
	with open(csv_filepath, newline='', encoding='utf-8') as csv_file:
		csv_file_reader = csv.reader(csv_file, dialect='excel', delimiter=',')

		# Attempt to read the first line of the CSV file, which contains the
		# field names
		try:
			header_row = next(csv_file_reader)
		except StopIteration:
			print(f'CSV file {csv_filepath} does not contain a header row!',
				file=sys.stderr)
			quit()

		# Remove the UTF-8 BOM (byte order mark) at the beginning of the first
		# field if it is present
		if header_row[0][0] == '\ufeff':
			header_row[0] = header_row[0][1:]
		line += 1

		# Read all the remaining lines in the CSV file one at a time
		for row in csv_file_reader:
			# Initialise the dictionary for the specified filepath
			try:
				filename = row[1].strip()
				if filename:
					file_data[filename] = {}

					# Get the values of all the columns except the first two
					# ('Action' and 'File Path')
					for column in range(2,len(csv_field_names)):
						if row[column] != '':
							file_data[filename][csv_field_names[column]] = \
								row[column].strip()

					# Get the size of the file in bytes
					try:
						file_data[filename]['Size'] = int(row[2])
					except KeyError:
						pass
					# If the size is not an integer, then display an error
					# message and delete it from the dictionary
					except ValueError:
						print(f'{csv_filepath}, line {line}: Size of file \
{filename} is not valid!', file=sys.stderr)
						del file_data[filename]['Size']

					# Get the upload date of the file and attempt to convert it
					# to a datetime date object
					try:
						if file_data[filename]['Upload Date'] != '?':
							upload_datetime = datetime.datetime.strptime(
								file_data[filename]['Upload Date'], '%d/%m/%Y')
							file_data[filename]['Upload Date'] = datetime.date(
								upload_datetime.year, upload_datetime.month,
								upload_datetime.day)
						else:
							del file_data[filename]['Upload Date']
					except KeyError:
						pass
					except ValueError:
						print(f'{csv_filepath}, line {line}: Upload date of \
file {filename} is not valid!', file=sys.stderr)
						del file_data[filename]['Upload Date']
						pass

			except IndexError:
				print(f'Missing columns in line {line} of {csv_filepath}!',
					file=sys.stderr)
			finally:
				line += 1

	return file_data


def read_cpcpower_csv_file(csv_filename):
	"""Read a CSV file that lists filepaths on the NVG FTP site at
<https://ftp.nvg.ntnu.no/pub/cpc/> and their corresponding ID numbers on the
CPC-POWER web site at <https://www.cpc-power.com/>.

If the ID number column is blank, it means that the ID number associated with
the file is unknown; this is converted to a value of None.

If the ID number column is 0, it means that the file has no entry on CPC-POWER.

Parameters:
csv_filename: The filepath of the CSV file.

Returns:
A dictionary containing filepaths as the keys, and the CPCSOFTS/CPC-POWER ID
numbers as the values.
"""
	cpcpower_data = {}

	line = 0
	with open(csv_filename, newline='', encoding='utf-8') as csv_file:
		csv_file_reader = csv.reader(csv_file, dialect='excel', delimiter=',')

		# Skip the first line of the CSV file, which contains the field names
		next(csv_file_reader)
		line += 1

		# Read all the remaining lines in the CSV file one at a time
		for row in csv_file_reader:
			# Get the filepath, which acts as the key
			filepath = row[0].strip()

			# Get the CPCSOFTS ID, which acts as the value

			cpcsofts_id_str = row[1].strip()
			try:
				if cpcsofts_id_str == '':
					cpcpower_data[filepath] = None
				else:
					cpcsofts_id = int(cpcsofts_id_str)
					if cpcsofts_id < 0:
						raise ValueError
					else:
						cpcpower_data[filepath] = cpcsofts_id
			except ValueError:
				print(('Invalid CPCSOFTS ID number for file {0} in {1}. The ID '
					+ 'number will be set to None.').format(filepath,
					csv_filename), file=sys.stderr)
				cpcpower_data[filepath] = None

	return cpcpower_data
