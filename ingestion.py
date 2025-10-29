import pandas as pd
from sqlalchemy import create_engine

# Connection details from your SQL Server
server = 'CTAADPG038QWT\\SQLEXPRESS2022'
database = 'db36385'
username = 'sa'
password = 'password_123'  # Replace with your actual password
driver = 'ODBC Driver 17 for SQL Server'

# Create the connection string
connection_string = f"mssql+pyodbc://{username}:{password}@{server}/{database}?driver={driver}"
engine = create_engine(connection_string)

#load data
patients_df = pd.read_excel(r'C:\Users\36385\Desktop\capstone\Docs\patients.xlsx')
doctors_df = pd.read_excel(r'C:\Users\36385\Desktop\capstone\Docs\doctors.xlsx')
studies_df = pd.read_excel(r'C:\Users\36385\Desktop\capstone\Docs\studies.xlsx')

# Write to SQL Server
patients_df.to_sql('patients', con=engine, if_exists='replace', index=False)
doctors_df.to_sql('doctors', con=engine, if_exists='replace', index=False)
studies_df.to_sql('studies', con=engine, if_exists='replace', index=False)

print("Data successfully ingested into SQL Server.")







