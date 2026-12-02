from db_manager import get_all_leads

leads = get_all_leads()

print("\nTotal saved leads:", len(leads))

for lead in leads:
    print("\nLead ID:", lead[0])
    print("Name:", lead[1])
    print("Company:", lead[2])
    print("Score:", lead[7])
    print("Category:", lead[8])
    print("Next Action:", lead[10])